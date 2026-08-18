"""Patient state and patient-specific medication constraints.

Patient state is kept strictly separate from literature facts.
"""

from enum import Enum

from pydantic import BaseModel, Field

from .provenance import ProvenanceRecord, SourceType
from .terminology import ConceptReference


class Sex(str, Enum):
    MALE = "MALE"
    FEMALE = "FEMALE"
    UNKNOWN = "UNKNOWN"


class PregnancyStatus(str, Enum):
    NOT_PREGNANT = "NOT_PREGNANT"
    PREGNANT = "PREGNANT"
    POSTPARTUM = "POSTPARTUM"
    LACTATING = "LACTATING"
    UNKNOWN = "UNKNOWN"


class Demographics(BaseModel):
    age_years: int | None = None
    sex: Sex = Sex.UNKNOWN
    pregnancy_status: PregnancyStatus = PregnancyStatus.UNKNOWN
    weight_kg: float | None = None


class RenalHepaticStatus(BaseModel):
    egfr_ml_min: float | None = None
    liver_disease_severity: str | None = None  # Child-Pugh, etc.
    dialysis: bool = False


class PatientObservation(BaseModel):
    """One fact about this patient."""

    concept: ConceptReference
    value: str | float | None = None
    unit: str | None = None
    observed_at: str | None = None  # ISO date or phase
    source_text: str | None = None  # original text that produced this observation
    provenance: ProvenanceRecord  # typically PATIENT_REPORTED or CLINICIAN_OBSERVED


class PatientState(BaseModel):
    """Facts about the current case."""

    patient_id: str = ""
    demographics: Demographics = Field(default_factory=Demographics)
    renal_hepatic: RenalHepaticStatus = Field(default_factory=RenalHepaticStatus)
    symptoms: list[PatientObservation] = Field(default_factory=list)
    diagnoses: list[PatientObservation] = Field(default_factory=list)
    medications: list[PatientObservation] = Field(default_factory=list)
    allergies: list[ConceptReference] = Field(default_factory=list)
    adverse_events: list[PatientObservation] = Field(default_factory=list)
    prior_responses: list[PatientObservation] = Field(default_factory=list)
    functional_status: list[PatientObservation] = Field(default_factory=list)
    labs: list[PatientObservation] = Field(default_factory=list)
    vitals: list[PatientObservation] = Field(default_factory=list)
    pharmacogenomic_notes: list[PatientObservation] = Field(default_factory=list)
    social_context: list[PatientObservation] = Field(default_factory=list)

    def add_observation(
        self,
        concept: ConceptReference,
        value: str | float | None = None,
        observed_at: str | None = None,
        source_type: SourceType = SourceType.PATIENT_REPORTED,
    ) -> PatientObservation:
        obs = PatientObservation(
            concept=concept,
            value=value,
            observed_at=observed_at,
            provenance=ProvenanceRecord(
                claim=f"{concept.display or concept.name} = {value}",
                status="SUPPORTED",
                source_type=source_type,
                evidence_level="UNKNOWN",
            ),
        )
        self.symptoms.append(obs)
        return obs


class PatientConstraint(BaseModel):
    """A constraint that influences medication selection for this patient."""

    category: str  # age, pregnancy, renal, hepatic, allergy, drug_interaction, etc.
    concept: ConceptReference | None = None
    reason: str
    effect: str  # e.g. avoid, reduce_dose, monitor
    provenance: ProvenanceRecord
