"""Canonical disorder model for a single psychiatric disorder.

A DisorderRecord separates diagnostic criteria from supporting features and
epidemiologic associations, attaches provenance to every claim, and encodes
differential-diagnosis relationships with discriminating features.
"""

from enum import Enum

from pydantic import BaseModel, Field

from .assessment import AssessmentInstrument
from .provenance import ProvenanceRecord
from .terminology import ConceptReference


class CriterionType(str, Enum):
    """Kind of diagnostic criterion."""

    REQUIRED = "REQUIRED"              # must be present
    CORE = "CORE"                      # core symptom
    ASSOCIATED = "ASSOCIATED"          # associated symptom
    DURATION = "DURATION"              # time requirement
    EXCLUSION = "EXCLUSION"            # must not be better explained by ...
    FUNCTIONAL = "FUNCTIONAL"          # functional impairment
    SEVERITY = "SEVERITY"              # used to gauge severity


class DiagnosticCriterion(BaseModel):
    """One structured diagnostic criterion."""

    code: str
    criterion_type: CriterionType
    text: str
    required: bool = False
    minimum_count: int | None = None
    duration_days: int | None = None
    provenance: ProvenanceRecord


class DisorderSpecifier(BaseModel):
    """A DSM-style specifier."""

    code: str
    name: str
    description: str = ""
    requires_evidence: list[str] = Field(default_factory=list)
    provenance: ProvenanceRecord


class SeverityLevel(str, Enum):
    MILD = "MILD"
    MODERATE = "MODERATE"
    SEVERE = "SEVERE"
    UNSPECIFIED = "UNSPECIFIED"


class EpidemiologicFact(BaseModel):
    """Prevalence, incidence, natural history, or risk-factor claim."""

    category: str  # prevalence, incidence, natural_history, risk_factor, comorbidity, etc.
    claim: str
    population: str = "general"
    provenance: ProvenanceRecord


class MedicalRuleOut(BaseModel):
    """A non-psychiatric condition that can mimic or cause the presentation."""

    condition: ConceptReference
    discriminating_features: list[str] = Field(default_factory=list)
    recommended_workup: list[str] = Field(default_factory=list)
    provenance: ProvenanceRecord


class DiscriminatingFeature(BaseModel):
    """A feature that raises, lowers, closes, or reopens a differential branch."""

    feature: str
    direction: str  # raises, lowers, closes, reopens
    target_disorder: ConceptReference
    rationale: str = ""
    provenance: ProvenanceRecord


class DisorderCategory(str, Enum):
    """Broad DSM-5-TR diagnostic category."""

    DEPRESSIVE = "DEPRESSIVE"
    BIPOLAR = "BIPOLAR"
    ANXIETY = "ANXIETY"
    TRAUMA_STRESSOR = "TRAUMA_STRESSOR"
    OBSESSIVE_COMPULSIVE = "OBSESSIVE_COMPULSIVE"
    NEURODEVELOPMENTAL = "NEURODEVELOPMENTAL"
    PSYCHOTIC = "PSYCHOTIC"
    SUBSTANCE_ADDICTIVE = "SUBSTANCE_ADDICTIVE"
    EATING = "EATING"
    PERSONALITY = "PERSONALITY"
    SOMATIC = "SOMATIC"
    DISSOCIATIVE = "DISSOCIATIVE"
    SLEEP_WAKE = "SLEEP_WAKE"
    NEUROCOGNITIVE = "NEUROCOGNITIVE"
    OTHER = "OTHER"


class DifferentialBranch(BaseModel):
    """One competing diagnosis."""

    disorder: ConceptReference
    overlap_summary: str = ""
    discriminating_features: list[DiscriminatingFeature] = Field(default_factory=list)
    priority: int = 5  # lower number = higher urgency
    provenance: ProvenanceRecord


class SafetyConsideration(BaseModel):
    """A safety concern specific to a disorder or its differential."""

    flag: str  # e.g. SUICIDALITY, MANIA, PSYCHOSIS, SEVERE_FUNCTIONAL_DECLINE
    description: str
    provenance: ProvenanceRecord


class TreatmentEvidence(BaseModel):
    """A treatment claim with provenance."""

    intervention: str
    indication: str = ""
    evidence_level: str = "GUIDELINE"  # GUIDELINE, RCT, META_ANALYSIS, REVIEW, EXPERT_OPINION
    provenance: ProvenanceRecord


class MedicationEvidence(BaseModel):
    """A medication treatment claim with provenance."""

    medication: ConceptReference
    indication: str = ""
    evidence_level: str = "FDA"  # FDA, GUIDELINE, RCT, META_ANALYSIS
    regulatory_status: str = "approved"  # approved, off-label, investigational
    provenance: ProvenanceRecord


class DisorderRecord(BaseModel):
    """Canonical model for one disorder.

    Every disorder the engine is allowed to reason about must populate this
    schema. Disorders referenced but not yet modeled are represented by a
    separate registry entry with `unmodeled=True` and must not enter normal
    scored hypothesis states.
    """

    concept: ConceptReference
    name: str
    category: DisorderCategory = DisorderCategory.OTHER
    aliases: list[str] = Field(default_factory=list)
    unmodeled: bool = False

    diagnostic_criteria: list[DiagnosticCriterion] = Field(default_factory=list)
    required_duration_days: int | None = None
    inclusion_criteria: list[str] = Field(default_factory=list)
    exclusion_criteria: list[str] = Field(default_factory=list)
    specifiers: list[DisorderSpecifier] = Field(default_factory=list)
    severity_criteria: list[DiagnosticCriterion] = Field(default_factory=list)

    differential_diagnoses: list[DifferentialBranch] = Field(default_factory=list)
    common_mimics: list[MedicalRuleOut] = Field(default_factory=list)

    epidemiology: list[EpidemiologicFact] = Field(default_factory=list)
    natural_history: list[EpidemiologicFact] = Field(default_factory=list)
    functional_impact: list[EpidemiologicFact] = Field(default_factory=list)
    risk_factors: list[EpidemiologicFact] = Field(default_factory=list)
    developmental_considerations: list[EpidemiologicFact] = Field(default_factory=list)
    comorbidities: list[EpidemiologicFact] = Field(default_factory=list)

    safety_considerations: list[SafetyConsideration] = Field(default_factory=list)
    treatment_evidence: list[TreatmentEvidence] = Field(default_factory=list)
    medication_evidence: list[MedicationEvidence] = Field(default_factory=list)

    assessment_instruments: list[AssessmentInstrument] = Field(default_factory=list)

    provenance: ProvenanceRecord  # source of the whole record (e.g. DSM-5-TR)
    version: str = ""
    last_reviewed: str = ""  # ISO date

    def required_criteria(self) -> list[DiagnosticCriterion]:
        return [c for c in self.diagnostic_criteria if c.required]

    def core_symptoms(self) -> list[DiagnosticCriterion]:
        return [c for c in self.diagnostic_criteria if c.criterion_type == CriterionType.CORE]

    def is_valid_for_reasoning(self) -> bool:
        """A disorder is ready for scored hypothesis states when it has criteria."""
        return not self.unmodeled and bool(self.diagnostic_criteria)
