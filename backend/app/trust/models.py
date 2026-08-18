"""
SQLAlchemy models for the Trust & Record-Request engine.

Kept in its own module (imported by app.main) so tables are auto-created by
`Base.metadata.create_all`. No PHI is stored here — only relationship metadata,
trust scores, and record-request contract terms/pointers.
"""
from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import (
    Boolean, Column, DateTime, ForeignKey, Integer, String, Text, JSON,
    Enum as SAEnum, UniqueConstraint, Index,
)

from app.database import Base


# ── Enums ─────────────────────────────────────────────────────────────────────

class TrustTier(str, enum.Enum):
    new = "new"                 # first contact — manual approval for everything
    returning = "returning"     # has come back — faster review, still manual
    established = "established"  # routine requests auto-approve
    trusted = "trusted"         # highest autonomy — broad requests self-execute


class RecordRequestType(str, enum.Enum):
    patient_self = "patient_self"   # patient requesting their own records
    org_request = "org_request"     # an organization requesting patient records


class RecordDelivery(str, enum.Enum):
    download = "download"
    secure_email = "secure_email"


class RecordRequestStatus(str, enum.Enum):
    draft = "draft"
    pending_patient = "pending_patient"
    auto_approved = "auto_approved"
    approved = "approved"
    executed = "executed"
    declined = "declined"
    expired = "expired"


# ── Trust relationship ────────────────────────────────────────────────────────

class PatientTrust(Base):
    """
    A trust relationship between a patient and a clinic/organization. Grows with
    interactions; the tier drives how much the patient can do automatically.
    `organization_id` NULL represents the patient's global/default trust profile.
    """
    __tablename__ = "patient_trust"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)

    tier = Column(SAEnum(TrustTier), default=TrustTier.new, nullable=False)
    score = Column(Integer, default=0, nullable=False)
    interaction_count = Column(Integer, default=0, nullable=False)
    training_completed = Column(Boolean, default=False, nullable=False)
    auto_approve_enabled = Column(Boolean, default=False, nullable=False)

    first_seen_at = Column(DateTime, default=datetime.utcnow)
    last_activity_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("patient_id", "organization_id", name="uq_patient_org_trust"),
    )


class TrustEvent(Base):
    """Append-only ledger of trust-affecting actions (drives the score)."""
    __tablename__ = "trust_events"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)
    event_type = Column(String(60), nullable=False)
    points = Column(Integer, default=0, nullable=False)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


# ── Record-request "contract" ─────────────────────────────────────────────────

class RecordRequestContract(Base):
    """
    A record request modeled as a simple, programmable consent contract. Depending
    on the patient's trust tier it either awaits manual approval or auto-approves
    and self-executes (download link or secure email). `terms_hash` fingerprints
    the agreed terms and is recorded on the tamper-evident audit chain on execute.
    """
    __tablename__ = "record_request_contracts"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)

    request_type = Column(SAEnum(RecordRequestType), default=RecordRequestType.patient_self, nullable=False)
    delivery = Column(SAEnum(RecordDelivery), default=RecordDelivery.download, nullable=False)
    scope = Column(JSON, nullable=False)          # list of FHIR resource types
    purpose = Column(Text, nullable=True)
    recipient_email = Column(String(255), nullable=True)

    status = Column(SAEnum(RecordRequestStatus), default=RecordRequestStatus.draft, nullable=False)
    terms = Column(JSON, nullable=True)           # the programmable contract terms
    terms_hash = Column(String(66), nullable=True)  # 0x + sha256(terms)
    decision_reason = Column(Text, nullable=True)
    auto_executed = Column(Boolean, default=False, nullable=False)

    download_token = Column(String(64), nullable=True, index=True)
    result_ref = Column(String(255), nullable=True)   # email id / artifact ref
    record_count = Column(Integer, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)
    executed_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)


Index("ix_record_request_patient_status", RecordRequestContract.patient_id, RecordRequestContract.status)
