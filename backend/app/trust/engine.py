"""
Trust engine — deterministic scoring, tiers, and per-tier autonomy policy.

The more a patient interacts with a clinic, the higher their trust score and the
more autonomy they earn (auto-approving routine record requests). New patients
must complete a basic training/verification protocol before reaching the
higher-autonomy tiers.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from .models import PatientTrust, TrustEvent, TrustTier, RecordRequestContract

logger = logging.getLogger(__name__)


# Points awarded per event type. Negative values erode trust.
POINTS: dict[str, int] = {
    "first_connection": 10,
    "identity_verified": 20,
    "training_completed": 15,
    "checkin_completed": 5,
    "record_shared": 5,
    "consent_signed": 5,
    "feedback_given": 2,
    "record_request_executed": 3,
    "revocation": -10,
    "dispute": -15,
}

# Ordered high → low. First threshold met wins.
_TIER_THRESHOLDS = [
    (TrustTier.trusted, 120),
    (TrustTier.established, 60),
    (TrustTier.returning, 25),
    (TrustTier.new, 0),
]

# Tiers that require the basic training protocol before they can be reached.
_TRAINING_GATED = {TrustTier.established, TrustTier.trusted}


def tier_for(score: int, training_completed: bool) -> TrustTier:
    """Map a score to a tier, gating the high-autonomy tiers on training."""
    for tier, threshold in _TIER_THRESHOLDS:
        if score >= threshold:
            if tier in _TRAINING_GATED and not training_completed:
                continue  # not yet eligible — keep looking down the ladder
            return tier
    return TrustTier.new


def policy_for(tier: TrustTier) -> dict:
    """Autonomy policy for a tier: what may happen without manual approval."""
    return {
        TrustTier.new: {
            "auto_approve_record_requests": False,
            "allowed_delivery": ["download"],
            "auto_scope": [],
            "requires_training": True,
            "description": "New relationship. Every request needs manual patient approval.",
        },
        TrustTier.returning: {
            "auto_approve_record_requests": False,
            "allowed_delivery": ["download", "secure_email"],
            "auto_scope": [],
            "requires_training": False,
            "description": "Returning patient. Faster review; approvals still manual.",
        },
        TrustTier.established: {
            "auto_approve_record_requests": True,
            "allowed_delivery": ["download", "secure_email"],
            "auto_scope": ["Condition", "AllergyIntolerance", "MedicationRequest", "Observation"],
            "requires_training": False,
            "description": "Established trust. Routine record requests auto-approve.",
        },
        TrustTier.trusted: {
            "auto_approve_record_requests": True,
            "allowed_delivery": ["download", "secure_email"],
            "auto_scope": ["Patient", "Condition", "AllergyIntolerance", "MedicationRequest",
                           "Observation", "Encounter", "DiagnosticReport"],
            "requires_training": False,
            "description": "Highest autonomy. Broad record requests auto-approve and self-execute.",
        },
    }[tier]


def next_tier_hint(trust: PatientTrust) -> dict:
    """How far to the next tier, for patient-facing progress UIs."""
    order = [TrustTier.new, TrustTier.returning, TrustTier.established, TrustTier.trusted]
    thresholds = {t: thr for t, thr in _TIER_THRESHOLDS}
    try:
        idx = order.index(trust.tier)
    except ValueError:
        idx = 0
    if idx >= len(order) - 1:
        return {"at_max_tier": True}
    nxt = order[idx + 1]
    hint = {"next_tier": nxt.value, "points_needed": max(0, thresholds[nxt] - (trust.score or 0))}
    if nxt in _TRAINING_GATED and not trust.training_completed:
        hint["training_required"] = True
    return hint


def get_or_create_trust(db: Session, patient_id: int, organization_id: Optional[int]) -> PatientTrust:
    trust = (
        db.query(PatientTrust)
        .filter(PatientTrust.patient_id == patient_id,
                PatientTrust.organization_id == organization_id)
        .first()
    )
    if trust:
        return trust
    trust = PatientTrust(patient_id=patient_id, organization_id=organization_id)
    db.add(trust)
    db.flush()
    return trust


def record_event(
    db: Session,
    patient_id: int,
    organization_id: Optional[int],
    event_type: str,
    note: Optional[str] = None,
    points: Optional[int] = None,
) -> PatientTrust:
    """Append a trust event, recompute the score/tier, and persist."""
    trust = get_or_create_trust(db, patient_id, organization_id)

    pts = POINTS.get(event_type, 0) if points is None else int(points)
    db.add(TrustEvent(
        patient_id=patient_id, organization_id=organization_id,
        event_type=event_type, points=pts, note=note,
    ))

    trust.score = max(0, int(trust.score or 0) + pts)
    trust.interaction_count = int(trust.interaction_count or 0) + 1
    if event_type == "training_completed":
        trust.training_completed = True
    trust.tier = tier_for(trust.score, trust.training_completed)
    trust.auto_approve_enabled = policy_for(trust.tier)["auto_approve_record_requests"]
    trust.last_activity_at = datetime.utcnow()

    db.commit()
    db.refresh(trust)
    return trust


def evaluate_request(contract: RecordRequestContract, trust: PatientTrust) -> dict:
    """Decide whether a record request can auto-approve under the tier policy."""
    pol = policy_for(trust.tier)
    delivery = contract.delivery.value if hasattr(contract.delivery, "value") else str(contract.delivery)

    if delivery not in pol["allowed_delivery"]:
        return {"auto": False, "reason": f"{delivery} delivery is not allowed at tier '{trust.tier.value}'"}
    if not pol["auto_approve_record_requests"]:
        return {"auto": False, "reason": f"tier '{trust.tier.value}' requires manual patient approval"}

    scope = set(contract.scope or [])
    allowed = set(pol["auto_scope"])
    if not scope.issubset(allowed):
        return {
            "auto": False,
            "reason": "requested scope exceeds the auto-approve scope for this tier",
            "auto_scope": sorted(allowed),
            "requested_scope": sorted(scope),
        }
    return {"auto": True, "reason": f"auto-approved under tier '{trust.tier.value}' policy"}


def trust_summary(trust: PatientTrust) -> dict:
    """Serialize a trust relationship for API responses."""
    return {
        "patient_id": trust.patient_id,
        "organization_id": trust.organization_id,
        "tier": trust.tier.value,
        "score": trust.score,
        "interaction_count": trust.interaction_count,
        "training_completed": trust.training_completed,
        "auto_approve_enabled": trust.auto_approve_enabled,
        "policy": policy_for(trust.tier),
        "progress": next_tier_hint(trust),
        "last_activity_at": trust.last_activity_at.isoformat() if trust.last_activity_at else None,
    }
