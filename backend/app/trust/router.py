"""
Trust & Record-Request API.

Trust:
  GET  /api/trust/policy                              tier -> autonomy policy matrix
  GET  /api/trust/patients/{pid}                      trust across relationships
  POST /api/trust/patients/{pid}/events              record a trust-affecting event
  POST /api/trust/patients/{pid}/training/complete   complete basic training protocol

Record-request "contracts":
  POST /api/trust/record-requests                    create (auto-executes if tier allows)
  GET  /api/trust/record-requests                    list (filter by patient/status)
  GET  /api/trust/record-requests/{id}               details
  POST /api/trust/record-requests/{id}/approve       patient approves -> execute
  POST /api/trust/record-requests/{id}/decline       patient declines
  POST /api/trust/record-requests/{id}/execute       (re)run delivery
  GET  /api/trust/record-requests/{id}/download       one-time FHIR bundle download
"""
from __future__ import annotations

import hashlib
import json
import logging
import secrets
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Patient

from . import engine
from .bundle import build_patient_bundle
from .models import (
    PatientTrust, RecordRequestContract, TrustTier,
    RecordRequestType, RecordDelivery, RecordRequestStatus,
)
from app.integration.audit.recorder import append_audit
from app.integration.audit.models import AuditAction

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/trust", tags=["trust"])


# ── Helpers ───────────────────────────────────────────────────────────────────

def _require_patient(db: Session, patient_id: int) -> Patient:
    p = db.query(Patient).filter(Patient.id == patient_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")
    return p


def _terms_hash(terms: dict) -> str:
    return "0x" + hashlib.sha256(json.dumps(terms, sort_keys=True).encode()).hexdigest()


def _download_url(contract: RecordRequestContract) -> str:
    base = settings.BASE_URL.rstrip("/")
    return f"{base}/api/trust/record-requests/{contract.id}/download?token={contract.download_token}"


def _contract_out(contract: RecordRequestContract, include_download: bool = False) -> dict:
    out = {
        "id": contract.id,
        "patient_id": contract.patient_id,
        "organization_id": contract.organization_id,
        "request_type": contract.request_type.value,
        "delivery": contract.delivery.value,
        "scope": contract.scope,
        "purpose": contract.purpose,
        "recipient_email": contract.recipient_email,
        "status": contract.status.value,
        "terms_hash": contract.terms_hash,
        "decision_reason": contract.decision_reason,
        "auto_executed": contract.auto_executed,
        "record_count": contract.record_count,
        "created_at": contract.created_at.isoformat() if contract.created_at else None,
        "resolved_at": contract.resolved_at.isoformat() if contract.resolved_at else None,
        "executed_at": contract.executed_at.isoformat() if contract.executed_at else None,
        "expires_at": contract.expires_at.isoformat() if contract.expires_at else None,
    }
    if include_download and contract.download_token and contract.status == RecordRequestStatus.executed:
        out["download_url"] = _download_url(contract)
    return out


def _send_secure_email(recipient: str, download_url: str, purpose: Optional[str]) -> dict:
    if not settings.RESEND_API_KEY:
        return {"sent": False, "reason": "email_not_configured", "download_url": download_url}
    try:
        import resend
        resend.api_key = settings.RESEND_API_KEY
        html = (
            "<p>A CareOS health-record package has been securely shared with you.</p>"
            f"<p><strong>Purpose:</strong> {purpose or 'Not specified'}</p>"
            f'<p><a href="{download_url}">Download the record bundle</a></p>'
            "<p>This is a secure link tied to a one-time access token.</p>"
        )
        resp = resend.Emails.send({
            "from": settings.RESEND_FROM_EMAIL,
            "to": [recipient],
            "subject": "Your CareOS health record package",
            "html": html,
        })
        email_id = resp.get("id") if isinstance(resp, dict) else str(resp)
        return {"sent": True, "id": email_id}
    except Exception as exc:  # noqa: BLE001
        logger.exception("secure email send failed")
        return {"sent": False, "reason": str(exc), "download_url": download_url}


def _execute(db: Session, contract: RecordRequestContract) -> dict:
    """Perform the record delivery: build the bundle, mark executed, audit egress."""
    _bundle, count = build_patient_bundle(db, contract.patient_id, contract.scope)

    if not contract.download_token:
        contract.download_token = secrets.token_urlsafe(32)
    contract.record_count = count
    contract.status = RecordRequestStatus.executed
    now = datetime.utcnow()
    contract.executed_at = now
    contract.resolved_at = contract.resolved_at or now
    db.commit()

    # Record PHI egress on the tamper-evident audit chain.
    try:
        append_audit(
            db,
            actor=f"patient:{contract.patient_id}",
            action=AuditAction.phi_read,
            resource_type="RecordRequestContract",
            resource_id=str(contract.id),
            content_sha256=(contract.terms_hash[2:] if contract.terms_hash else None),
            extra={"delivery": contract.delivery.value, "scope": contract.scope,
                   "record_count": count, "organization_id": contract.organization_id},
        )
        db.commit()
    except Exception:  # noqa: BLE001
        db.rollback()

    # Reward the interaction (drives trust up over time).
    engine.record_event(db, contract.patient_id, contract.organization_id, "record_request_executed")

    result: dict = {"record_count": count, "delivery": contract.delivery.value,
                    "download_url": _download_url(contract)}
    if contract.delivery == RecordDelivery.secure_email and contract.recipient_email:
        email_result = _send_secure_email(contract.recipient_email, _download_url(contract), contract.purpose)
        contract.result_ref = email_result.get("id")
        db.commit()
        result["email"] = email_result
    return result


# ── Trust endpoints ───────────────────────────────────────────────────────────

@router.get("/policy")
def trust_policy():
    """The tier -> autonomy policy matrix, point values, and thresholds."""
    return {
        "tiers": {t.value: engine.policy_for(t) for t in TrustTier},
        "points": engine.POINTS,
        "thresholds": {t.value: thr for t, thr in engine._TIER_THRESHOLDS},
    }


@router.get("/patients/{patient_id}")
def get_trust(patient_id: int, organization_id: Optional[int] = Query(None), db: Session = Depends(get_db)):
    _require_patient(db, patient_id)
    if organization_id is not None:
        trust = engine.get_or_create_trust(db, patient_id, organization_id)
        db.commit()
        return engine.trust_summary(trust)
    rows = db.query(PatientTrust).filter(PatientTrust.patient_id == patient_id).all()
    return {"patient_id": patient_id, "relationships": [engine.trust_summary(t) for t in rows]}


class TrustEventIn(BaseModel):
    organization_id: Optional[int] = None
    event_type: str
    note: Optional[str] = None
    points: Optional[int] = None


@router.post("/patients/{patient_id}/events")
def add_trust_event(patient_id: int, body: TrustEventIn, db: Session = Depends(get_db)):
    _require_patient(db, patient_id)
    trust = engine.record_event(db, patient_id, body.organization_id, body.event_type, body.note, body.points)
    return {"event_recorded": body.event_type, "points_applied": engine.POINTS.get(body.event_type, body.points or 0),
            **engine.trust_summary(trust)}


class OrgBody(BaseModel):
    organization_id: Optional[int] = None


@router.post("/patients/{patient_id}/training/complete")
def complete_training(patient_id: int, body: OrgBody, db: Session = Depends(get_db)):
    _require_patient(db, patient_id)
    trust = engine.record_event(db, patient_id, body.organization_id,
                                "training_completed", "basic training protocol completed")
    return engine.trust_summary(trust)


# ── Record-request contract endpoints ─────────────────────────────────────────

class RecordRequestIn(BaseModel):
    patient_id: int
    organization_id: Optional[int] = None
    request_type: RecordRequestType = RecordRequestType.patient_self
    delivery: RecordDelivery = RecordDelivery.download
    scope: List[str]
    purpose: Optional[str] = None
    recipient_email: Optional[EmailStr] = None
    expires_days: int = 7


@router.post("/record-requests", status_code=201)
def create_record_request(body: RecordRequestIn, db: Session = Depends(get_db)):
    _require_patient(db, body.patient_id)
    if not body.scope:
        raise HTTPException(status_code=400, detail="scope must list at least one FHIR resource type")
    if body.delivery == RecordDelivery.secure_email and not body.recipient_email:
        raise HTTPException(status_code=400, detail="recipient_email is required for secure_email delivery")

    trust = engine.get_or_create_trust(db, body.patient_id, body.organization_id)
    db.commit()

    terms = {
        "patient_id": body.patient_id,
        "organization_id": body.organization_id,
        "request_type": body.request_type.value,
        "delivery": body.delivery.value,
        "scope": sorted(body.scope),
        "purpose": body.purpose or "",
        "created": datetime.utcnow().isoformat(),
    }

    contract = RecordRequestContract(
        patient_id=body.patient_id,
        organization_id=body.organization_id,
        request_type=body.request_type,
        delivery=body.delivery,
        scope=sorted(body.scope),
        purpose=body.purpose,
        recipient_email=body.recipient_email,
        terms=terms,
        terms_hash=_terms_hash(terms),
        status=RecordRequestStatus.draft,
        expires_at=datetime.utcnow() + timedelta(days=max(1, body.expires_days)),
    )
    db.add(contract)
    db.flush()

    decision = engine.evaluate_request(contract, trust)
    contract.decision_reason = decision["reason"]

    execution = None
    if decision["auto"]:
        contract.status = RecordRequestStatus.auto_approved
        contract.auto_executed = True
        db.commit()
        execution = _execute(db, contract)
    else:
        contract.status = RecordRequestStatus.pending_patient
        db.commit()

    db.refresh(contract)
    return {
        "contract": _contract_out(contract, include_download=True),
        "decision": decision,
        "execution": execution,
    }


@router.get("/record-requests")
def list_record_requests(
    patient_id: Optional[int] = Query(None),
    status: Optional[RecordRequestStatus] = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(RecordRequestContract)
    if patient_id is not None:
        q = q.filter(RecordRequestContract.patient_id == patient_id)
    if status is not None:
        q = q.filter(RecordRequestContract.status == status)
    rows = q.order_by(RecordRequestContract.created_at.desc()).all()
    return [_contract_out(c) for c in rows]


@router.get("/record-requests/{contract_id}")
def get_record_request(contract_id: int, db: Session = Depends(get_db)):
    c = db.query(RecordRequestContract).filter(RecordRequestContract.id == contract_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Record request not found")
    return _contract_out(c, include_download=True)


@router.post("/record-requests/{contract_id}/approve")
def approve_record_request(contract_id: int, db: Session = Depends(get_db)):
    c = db.query(RecordRequestContract).filter(RecordRequestContract.id == contract_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Record request not found")
    if c.status not in (RecordRequestStatus.pending_patient,):
        raise HTTPException(status_code=400, detail=f"Cannot approve a request that is '{c.status.value}'")
    c.status = RecordRequestStatus.approved
    c.resolved_at = datetime.utcnow()
    db.commit()
    execution = _execute(db, c)
    db.refresh(c)
    return {"contract": _contract_out(c, include_download=True), "execution": execution}


@router.post("/record-requests/{contract_id}/decline")
def decline_record_request(contract_id: int, db: Session = Depends(get_db)):
    c = db.query(RecordRequestContract).filter(RecordRequestContract.id == contract_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Record request not found")
    if c.status in (RecordRequestStatus.executed, RecordRequestStatus.declined):
        raise HTTPException(status_code=400, detail=f"Cannot decline a request that is '{c.status.value}'")
    c.status = RecordRequestStatus.declined
    c.resolved_at = datetime.utcnow()
    db.commit()
    return _contract_out(c)


@router.post("/record-requests/{contract_id}/execute")
def execute_record_request(contract_id: int, db: Session = Depends(get_db)):
    c = db.query(RecordRequestContract).filter(RecordRequestContract.id == contract_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Record request not found")
    if c.status not in (RecordRequestStatus.approved, RecordRequestStatus.auto_approved, RecordRequestStatus.executed):
        raise HTTPException(status_code=400, detail=f"Request must be approved before execution (is '{c.status.value}')")
    execution = _execute(db, c)
    db.refresh(c)
    return {"contract": _contract_out(c, include_download=True), "execution": execution}


@router.get("/record-requests/{contract_id}/download")
def download_record_request(contract_id: int, token: str = Query(...), db: Session = Depends(get_db)):
    c = db.query(RecordRequestContract).filter(RecordRequestContract.id == contract_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Record request not found")
    if c.status != RecordRequestStatus.executed or not c.download_token:
        raise HTTPException(status_code=409, detail="Record request has not been executed")
    if not secrets.compare_digest(token, c.download_token):
        raise HTTPException(status_code=403, detail="Invalid download token")
    if c.expires_at and c.expires_at < datetime.utcnow():
        raise HTTPException(status_code=410, detail="Download link has expired")

    bundle, _count = build_patient_bundle(db, c.patient_id, c.scope)
    return JSONResponse(content=bundle, media_type="application/fhir+json")
