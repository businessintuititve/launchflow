"""
Hospital onboarding — self-service EHR connection requests + admin review queue.

Flow
----
1. A hospital submits its connection details via the PUBLIC form
   (``POST /api/onboarding/requests``). This creates a ``ConnectionRequest`` in
   ``pending`` — it is NOT yet an Organization, so no adapter/CareOS code ever
   touches an unvetted endpoint.

2. A platform admin (``X-Admin-Key`` passcode) reviews the queue and either
   approves (``…/approve`` — promotes the request into an ``Organization``,
   optionally correcting fields first) or rejects (``…/reject``).

Because approval is the only path that creates an ``Organization``, the
``organizations`` table only ever holds vetted, approved connections.
"""
from __future__ import annotations

import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.admin_auth import require_admin
from app.database import get_db
from app.models import (
    ConnectionRequest, ConnectionRequestStatus, Organization, EhrVendor,
)
from app.schemas import (
    ConnectionRequestCreate, ConnectionRequestPublicOut, ConnectionRequestOut,
    ConnectionRequestApprove, ConnectionRequestReject, OrganizationOut,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/onboarding", tags=["onboarding"])


# ── Helpers ──────────────────────────────────────────────────────────────────

def _coerce_vendor(value):
    """Accept an EhrVendor name/value string; default to 'other'."""
    if value is None or value == "":
        return None
    if isinstance(value, EhrVendor):
        return value
    try:
        return EhrVendor(value)
    except ValueError:
        return EhrVendor.other


def _to_out(req: ConnectionRequest) -> ConnectionRequestOut:
    """Serialize a request for the admin console, hiding the secret itself but
    signalling whether one is on file."""
    out = ConnectionRequestOut.model_validate(req)
    out.has_client_secret = bool(req.client_secret)
    return out


def _get_request(req_id: int, db: Session) -> ConnectionRequest:
    req = db.query(ConnectionRequest).get(req_id)
    if not req:
        raise HTTPException(status_code=404, detail="Connection request not found")
    return req


# ── 1. Public intake ─────────────────────────────────────────────────────────

@router.post("/requests", response_model=ConnectionRequestPublicOut, status_code=201)
def submit_connection_request(
    payload: ConnectionRequestCreate,
    db: Session = Depends(get_db),
):
    """Public: a hospital submits its EHR connection details for review.

    No authentication — this is the front door for onboarding. The submission
    lands in the admin queue as ``pending`` and never auto-connects.
    """
    org_name = (payload.org_name or "").strip()
    fhir_base_url = (payload.fhir_base_url or "").strip()
    if not org_name:
        raise HTTPException(status_code=422, detail="Hospital / organization name is required")
    if not fhir_base_url.lower().startswith(("http://", "https://")):
        raise HTTPException(status_code=422, detail="A valid FHIR base URL (http/https) is required")

    # Light idempotency: collapse an identical still-pending resubmission.
    existing = (
        db.query(ConnectionRequest)
        .filter(
            ConnectionRequest.status == ConnectionRequestStatus.pending,
            ConnectionRequest.org_name == org_name,
            ConnectionRequest.fhir_base_url == fhir_base_url,
        )
        .first()
    )
    if existing:
        return existing

    req = ConnectionRequest(
        org_name=org_name,
        fhir_base_url=fhir_base_url,
        contact_name=(payload.contact_name or None),
        contact_email=(payload.contact_email or None),
        ehr_vendor=(payload.ehr_vendor or None),
        ehr_system_name=(payload.ehr_system_name or None),
        client_id=(payload.client_id or None),
        client_secret=(payload.client_secret or None),
        redirect_uri=(payload.redirect_uri or None),
        smart_discovery_mode=(payload.smart_discovery_mode or "smart_config"),
        fhir_profile=(payload.fhir_profile or "r4"),
        notes=(payload.notes or None),
        status=ConnectionRequestStatus.pending,
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    logger.info("New connection request #%s from '%s' (%s)", req.id, org_name, fhir_base_url)
    return req


# ── 2. Admin: auth check + queue ─────────────────────────────────────────────

@router.get("/auth/check")
def auth_check(_: bool = Depends(require_admin)):
    """Validate an admin passcode (used by the admin console login gate)."""
    return {"ok": True}


@router.get("/requests", response_model=list[ConnectionRequestOut])
def list_connection_requests(
    status: str | None = Query(default=None, description="pending | approved | rejected"),
    db: Session = Depends(get_db),
    _: bool = Depends(require_admin),
):
    """Admin: the onboarding review queue, newest first."""
    q = db.query(ConnectionRequest)
    if status:
        try:
            q = q.filter(ConnectionRequest.status == ConnectionRequestStatus(status))
        except ValueError:
            raise HTTPException(status_code=422, detail=f"Unknown status '{status}'")
    rows = q.order_by(desc(ConnectionRequest.created_at)).all()
    return [_to_out(r) for r in rows]


@router.get("/requests/{req_id}", response_model=ConnectionRequestOut)
def get_connection_request(
    req_id: int,
    db: Session = Depends(get_db),
    _: bool = Depends(require_admin),
):
    return _to_out(_get_request(req_id, db))


# ── 3. Admin: approve / reject ───────────────────────────────────────────────

@router.post("/requests/{req_id}/approve")
def approve_connection_request(
    req_id: int,
    payload: ConnectionRequestApprove | None = None,
    db: Session = Depends(get_db),
    _: bool = Depends(require_admin),
):
    """Admin: promote a pending request into a live EHR ``Organization``.

    Optional overrides in the body let the admin correct any field before the
    connection is created (e.g. fix the vendor or supply the secret).
    """
    req = _get_request(req_id, db)
    if req.status != ConnectionRequestStatus.pending:
        raise HTTPException(
            status_code=409,
            detail=f"Request already {req.status.value}",
        )

    o = payload or ConnectionRequestApprove()

    def pick(override, base):
        return override if override not in (None, "") else base

    org = Organization(
        name=pick(o.name, req.org_name),
        type=pick(o.type, "Hospital / Clinic"),
        contact_email=pick(o.contact_email, req.contact_email),
        ehr_system_name=pick(o.ehr_system_name, req.ehr_system_name),
        client_id=pick(o.client_id, req.client_id) or None,
        client_secret=pick(o.client_secret, req.client_secret) or None,
        redirect_uri=pick(o.redirect_uri, req.redirect_uri) or None,
        fhir_base_url=pick(o.fhir_base_url, req.fhir_base_url),
        ehr_vendor=_coerce_vendor(pick(o.ehr_vendor, req.ehr_vendor)),
        smart_discovery_mode=pick(o.smart_discovery_mode, req.smart_discovery_mode) or "smart_config",
        fhir_profile=pick(o.fhir_profile, req.fhir_profile) or "r4",
        careos_enabled=bool(o.careos_enabled) if o.careos_enabled is not None else False,
    )
    db.add(org)
    try:
        db.flush()  # assign org.id, surface unique-constraint errors early
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        logger.exception("Approve failed creating org for request #%s", req_id)
        raise HTTPException(
            status_code=400,
            detail=f"Could not create connection (possibly a duplicate client_id): {exc}",
        )

    req.status = ConnectionRequestStatus.approved
    req.review_note = o.review_note or req.review_note
    req.reviewed_at = datetime.utcnow()
    req.created_org_id = org.id
    db.commit()
    db.refresh(org)
    db.refresh(req)
    logger.info("Approved connection request #%s → org #%s (%s)", req_id, org.id, org.name)
    return {"request": _to_out(req), "organization": OrganizationOut.model_validate(org)}


@router.post("/requests/{req_id}/reject", response_model=ConnectionRequestOut)
def reject_connection_request(
    req_id: int,
    payload: ConnectionRequestReject | None = None,
    db: Session = Depends(get_db),
    _: bool = Depends(require_admin),
):
    """Admin: reject a pending request (optionally with a reason)."""
    req = _get_request(req_id, db)
    if req.status != ConnectionRequestStatus.pending:
        raise HTTPException(status_code=409, detail=f"Request already {req.status.value}")
    req.status = ConnectionRequestStatus.rejected
    req.review_note = (payload.review_note if payload else None) or None
    req.reviewed_at = datetime.utcnow()
    db.commit()
    db.refresh(req)
    logger.info("Rejected connection request #%s", req_id)
    return _to_out(req)
