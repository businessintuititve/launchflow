"""Validated assessment instruments and their diagnostic roles."""

from enum import Enum

from pydantic import BaseModel, Field

from .provenance import ProvenanceRecord
from .terminology import ConceptReference


class InstrumentPurpose(str, Enum):
    """What an instrument actually establishes."""

    SCREENING = "SCREENING"          # raises suspicion; not diagnosis
    DIAGNOSTIC = "DIAGNOSTIC"        # contributes to formal diagnosis
    SEVERITY = "SEVERITY"            # symptom severity
    MONITORING = "MONITORING"        # tracks change over time
    FUNCTIONAL = "FUNCTIONAL"        # functional impairment / quality of life


class AdministrationType(str, Enum):
    PATIENT_REPORTED = "PATIENT_REPORTED"
    CLINICIAN_ADMINISTERED = "CLINICIAN_ADMINISTERED"
    INFORMANT_REPORTED = "INFORMANT_REPORTED"
    COMPUTERIZED = "COMPUTERIZED"


class ScoreInterpretation(BaseModel):
    """A score range and what it means."""

    label: str
    min_score: float | None = None
    max_score: float | None = None
    description: str = ""
    is_diagnostic_threshold: bool = False


class AssessmentInstrument(BaseModel):
    """A validated instrument with its purpose and limitations."""

    concept: ConceptReference
    purposes: list[InstrumentPurpose]
    administration: list[AdministrationType]
    target_conditions: list[ConceptReference] = Field(default_factory=list)
    num_items: int | None = None
    time_minutes: int | None = None
    score_range: tuple[float | None, float | None] | None = None
    interpretations: list[ScoreInterpretation] = Field(default_factory=list)
    cannot_be_used_for: list[str] = Field(default_factory=list)
    provenance: ProvenanceRecord
    notes: str = ""
