"""Provenance and evidence-hierarchy models.

Every medically consequential claim carries a ProvenanceRecord describing where
it came from, how strong the source is, when it was retrieved, and whether it
applies to the patient at hand.
"""

from datetime import UTC, datetime
from enum import Enum

from pydantic import BaseModel, Field


class SourceType(str, Enum):
    """Authority source categories.

    Source-role boundaries:
    - TERMINOLOGY establishes identity/form/strength relationships only.
    - FDA_LABEL establishes approved labeling facts.
    - GUIDELINE establishes recommended practice.
    - SYSTEMATIC_REVIEW / TRIAL / PRIMARY_LITERATURE fill evidence gaps.
    - PATIENT_REPORTED / CLINICIAN_OBSERVED establish facts about the case.
    - MODEL_PROPOSED is explicitly not authoritative.
    - EVIDENCE_GAP means no approved source was found.
    """

    FDA_LABEL = "FDA_LABEL"
    GUIDELINE = "GUIDELINE"
    SYSTEMATIC_REVIEW = "SYSTEMATIC_REVIEW"
    META_ANALYSIS = "META_ANALYSIS"
    TRIAL = "TRIAL"
    PRIMARY_LITERATURE = "PRIMARY_LITERATURE"
    EXPERT_CONSENSUS = "EXPERT_CONSENSUS"
    TERMINOLOGY = "TERMINOLOGY"
    PATIENT_REPORTED = "PATIENT_REPORTED"
    CLINICIAN_OBSERVED = "CLINICIAN_OBSERVED"
    CLINICIAN_OVERRIDE = "CLINICIAN_OVERRIDE"
    MODEL_PROPOSED = "MODEL_PROPOSED"
    EVIDENCE_GAP = "EVIDENCE_GAP"


class EvidenceLevel(str, Enum):
    """Evidence hierarchy for medical claims."""

    REGULATORY = "REGULATORY"              # e.g. FDA labeling
    GUIDELINE = "GUIDELINE"                # current professional guideline
    SYNTHESIS = "SYNTHESIS"                # systematic review / meta-analysis
    TRIAL = "TRIAL"                        # high-quality RCT or cohort
    OBSERVATIONAL = "OBSERVATIONAL"        # non-randomized primary literature
    EXPERT = "EXPERT"                      # expert consensus / narrative review
    TERMINOLOGY_ONLY = "TERMINOLOGY_ONLY"  # identity only, no clinical claim
    UNKNOWN = "UNKNOWN"


class ClaimStatus(str, Enum):
    """Lifecycle of a claim inside the reasoning system."""

    PROPOSED = "PROPOSED"            # generated or hypothesized, not yet verified
    SUPPORTED = "SUPPORTED"          # backed by an approved source
    UNVERIFIED = "UNVERIFIED"        # retrieval failed or source is missing
    REJECTED = "REJECTED"            # contradicted by stronger evidence
    CONTRADICTED = "CONTRADICTED"    # another authoritative source disagrees
    OVERRIDDEN = "OVERRIDDEN"        # clinician overrode the system conclusion
    EVIDENCE_GAP = "EVIDENCE_GAP"    # required evidence not available


class ProvenanceRecord(BaseModel):
    """Claim-level provenance.

    Example:
        {
            "claim": "Sertraline is an SSRI.",
            "status": "SUPPORTED",
            "source_type": "TERMINOLOGY",
            "source_id": "RXNORM:36437",
            "source_version": "RxNorm 08032026",
            "evidence_span": "IN|sertraline",
            "publication_date": "2026-08-03",
            "retrieved_at": "2026-08-09T15:00:00Z",
            "confidence": "established",
            "patient_applicability": "general",
            "evidence_level": "TERMINOLOGY_ONLY"
        }
    """

    claim: str
    status: ClaimStatus
    source_type: SourceType
    source_id: str = ""
    source_version: str = ""
    evidence_span: str = ""
    publication_date: str | None = None
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    confidence: str = "unknown"  # established, probable, uncertain, theoretical
    patient_applicability: str = "general"  # general, population-specific, patient-specific
    evidence_level: EvidenceLevel = EvidenceLevel.UNKNOWN
    jurisdiction: str = ""  # e.g. "US-FDA", "APA", "WHO"
    notes: str = ""

    def to_context_text(self) -> str:
        """Short text representation for LLM context windows."""
        return (
            f"[{self.status}] {self.claim} "
            f"(source: {self.source_type.value} {self.source_id} "
            f"v{self.source_version}, evidence: {self.evidence_level.value})"
        )


class SourceRole(BaseModel):
    """Declared scope and authority of a knowledge source."""

    source_type: SourceType
    scope: str
    can_establish: list[str] = Field(default_factory=list)
    cannot_establish: list[str] = Field(default_factory=list)
    version_policy: str = ""  # how often it updates, e.g. "RxNorm monthly"
    expiry_policy: str = ""   # when the source should be re-verified


class Contradiction(BaseModel):
    """Two authoritative propositions that disagree."""

    claim_a: ProvenanceRecord
    claim_b: ProvenanceRecord
    populations: list[str] = Field(default_factory=list)
    resolution_rule: str = "preserve_both"  # preserve_both, prefer_newer, prefer_stronger

    def stronger_source(self) -> ProvenanceRecord:
        """Return the record with the higher evidence level."""
        order = [
            EvidenceLevel.REGULATORY,
            EvidenceLevel.GUIDELINE,
            EvidenceLevel.SYNTHESIS,
            EvidenceLevel.TRIAL,
            EvidenceLevel.OBSERVATIONAL,
            EvidenceLevel.EXPERT,
            EvidenceLevel.TERMINOLOGY_ONLY,
            EvidenceLevel.UNKNOWN,
        ]
        idx_a = order.index(self.claim_a.evidence_level)
        idx_b = order.index(self.claim_b.evidence_level)
        return self.claim_a if idx_a <= idx_b else self.claim_b
