"""Reasoning-state engine: hypotheses and transitions."""

from datetime import UTC, datetime
from enum import Enum

from pydantic import BaseModel, Field

from .provenance import ProvenanceRecord
from .terminology import ConceptReference


class HypothesisState(str, Enum):
    """Lifecycle state of a diagnostic or medication hypothesis."""

    DORMANT = "DORMANT"  # initialized but not yet licensed for psychiatric reasoning
    UNRESOLVED = "UNRESOLVED"
    ACTIVE = "ACTIVE"
    DEMOTED = "DEMOTED"
    REJECTED = "REJECTED"
    REOPENED = "REOPENED"
    UNMODELED_CANDIDATE = "UNMODELED_CANDIDATE"  # referenced but not yet modeled; no scoring allowed


class LicensingEvent(str, Enum):
    """Allowed reasons to create a new hypothesis branch or transition from dormant."""

    DOMAIN_ACTIVATION = "DOMAIN_ACTIVATION"
    NEW_SYMPTOM = "NEW_SYMPTOM"
    NEW_HISTORY = "NEW_HISTORY"
    RETRIEVED_EVIDENCE = "RETRIEVED_EVIDENCE"
    CONTRADICTION = "CONTRADICTION"
    ADVERSE_EVENT = "ADVERSE_EVENT"
    FAILED_RESPONSE = "FAILED_RESPONSE"
    CLINICIAN_OVERRIDE = "CLINICIAN_OVERRIDE"
    GUIDELINE_RECOMMENDATION = "GUIDELINE_RECOMMENDATION"


class TransitionEvent(BaseModel):
    """One auditable state transition."""

    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    from_state: HypothesisState | None = None
    to_state: HypothesisState
    reason: str
    licensing_event: LicensingEvent | None = None
    evidence: list[ProvenanceRecord] = Field(default_factory=list)
    triggered_by: str = ""  # e.g. user_input, retrieval, safety_interrupt


class Hypothesis(BaseModel):
    """A diagnostic or therapeutic possibility under consideration."""

    hypothesis_id: str
    concept: ConceptReference
    hypothesis_type: str  # disorder, medication, differential, mimic
    state: HypothesisState = HypothesisState.UNRESOLVED
    confidence: float = 0.0  # 0-1, system-internal; never a probability diagnosis
    evidence_for: list[ProvenanceRecord] = Field(default_factory=list)
    evidence_against: list[ProvenanceRecord] = Field(default_factory=list)
    reopen_if: list[str] = Field(default_factory=list)
    transitions: list[TransitionEvent] = Field(default_factory=list)
    clinical_action_eligible: bool = False

    def transition(
        self,
        to_state: HypothesisState,
        reason: str,
        licensing_event: LicensingEvent | None = None,
        evidence: list[ProvenanceRecord] | None = None,
        triggered_by: str = "",
    ) -> "Hypothesis":
        self.transitions.append(
            TransitionEvent(
                from_state=self.state,
                to_state=to_state,
                reason=reason,
                licensing_event=licensing_event,
                evidence=evidence or [],
                triggered_by=triggered_by,
            )
        )
        self.state = to_state
        return self


class EvidenceSufficiencyGate(BaseModel):
    """Decision record for the evidence sufficiency gate.

    pretrained claim -> PROPOSED -> authoritative retrieval -> supported? -> active state
    """

    claim: str
    proposed_by: str = "model"
    retrieval_query: str = ""
    retrieved_sources: list[ProvenanceRecord] = Field(default_factory=list)
    required_source_types: list[str] = Field(default_factory=list)
    status: str = "PROPOSED"  # PROPOSED, RETRIEVED, SUPPORTED, UNVERIFIED, EVIDENCE_GAP
    missing_sources: list[str] = Field(default_factory=list)
    confidence: str = "unknown"

    def is_sufficient(self) -> bool:
        return self.status == "SUPPORTED" and not self.missing_sources
