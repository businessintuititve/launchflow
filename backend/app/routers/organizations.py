from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.admin_auth import require_admin
from app.database import get_db
from app.models import Organization, EhrVendor, Clinician
from app.routers.clinicians import get_current_clinician
from app.schemas import (
    OrganizationOut, OrganizationCreate, OrganizationUpdate, CareosToggle,
)

router = APIRouter(prefix="/api/organizations", tags=["organizations"])


def _coerce_vendor(value):
    """Accept an EhrVendor name/value string; default to 'other'."""
    if value is None:
        return None
    if isinstance(value, EhrVendor):
        return value
    try:
        return EhrVendor(value)
    except ValueError:
        return EhrVendor.other


@router.get("", response_model=list[OrganizationOut])
def list_organizations(db: Session = Depends(get_db)):
    return db.query(Organization).all()


@router.get("/{org_id}", response_model=OrganizationOut)
def get_organization(org_id: int, db: Session = Depends(get_db)):
    org = db.query(Organization).get(org_id)
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    return org


@router.post("", response_model=OrganizationOut, status_code=201)
def create_organization(
    payload: OrganizationCreate,
    db: Session = Depends(get_db),
    _: bool = Depends(require_admin),
):
    """Register a new EHR connection (admin-only). Public onboarding goes through
    the ``/api/onboarding`` request queue instead."""
    data = payload.model_dump(exclude_unset=True)
    data["ehr_vendor"] = _coerce_vendor(data.get("ehr_vendor"))
    if not data.get("ehr_vendor"):
        data.pop("ehr_vendor", None)
    org = Organization(**data)
    db.add(org)
    db.commit()
    db.refresh(org)
    return org


@router.patch("/{org_id}", response_model=OrganizationOut)
def update_organization(
    org_id: int,
    payload: OrganizationUpdate,
    db: Session = Depends(get_db),
    _: bool = Depends(require_admin),
):
    org = db.query(Organization).get(org_id)
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    data = payload.model_dump(exclude_unset=True)
    if "ehr_vendor" in data:
        data["ehr_vendor"] = _coerce_vendor(data["ehr_vendor"])
    for key, value in data.items():
        setattr(org, key, value)
    db.commit()
    db.refresh(org)
    return org


@router.post("/{org_id}/careos", response_model=OrganizationOut)
def set_careos_enabled(
    org_id: int,
    payload: CareosToggle,
    db: Session = Depends(get_db),
    clinician: Optional[Clinician] = Depends(get_current_clinician),
):
    """Flip the CareOS integration switch for one EHR connection.

    Clinician-operated (session token) rather than admin-gated: toggling
    ``careos_enabled`` only switches the clinician's chart between the standard
    EHR view and the relational view. It exposes no connection secrets, so a
    signed-in clinician may flip it without the platform-admin passcode.
    """
    if clinician is None:
        raise HTTPException(
            status_code=401,
            detail="A clinician session is required to toggle CareOS",
        )
    org = db.query(Organization).get(org_id)
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    org.careos_enabled = payload.enabled
    db.commit()
    db.refresh(org)
    return org


@router.delete("/{org_id}", status_code=204)
def delete_organization(
    org_id: int,
    db: Session = Depends(get_db),
    _: bool = Depends(require_admin),
):
    org = db.query(Organization).get(org_id)
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    db.delete(org)
    db.commit()
