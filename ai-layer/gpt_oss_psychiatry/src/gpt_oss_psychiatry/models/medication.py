"""Medication identity, label, pharmacology, and interaction models."""

from enum import Enum

from pydantic import BaseModel, Field

from .provenance import ProvenanceRecord
from .terminology import ConceptReference


class DoseForm(str, Enum):
    TABLET = "TABLET"
    CAPSULE = "CAPSULE"
    ORAL_SOLUTION = "ORAL_SOLUTION"
    INJECTABLE = "INJECTABLE"
    PATCH = "PATCH"
    OTHER = "OTHER"


class MedicationIdentity(BaseModel):
    """RxNorm-style normalized medication identity.

    Keeps ingredient, clinical drug, brand, strength, and dose form distinct.
    """

    rxcui: str
    name: str
    tty: str  # RxNorm term type: IN, MIN, SCD, SBD, BN, etc.
    ingredient: ConceptReference | None = None
    clinical_drug: ConceptReference | None = None
    brand_name: str | None = None
    strength: str | None = None
    dose_form: DoseForm | None = None
    provenance: ProvenanceRecord


class Indication(BaseModel):
    """An approved indication with age/population constraints."""

    disorder: ConceptReference
    age_populations: list[str] = Field(default_factory=list)
    is_approved: bool = True
    provenance: ProvenanceRecord


class LabeledDoseInfo(BaseModel):
    """A labeled dosing entry."""

    population: str = "adults"
    formulation: str = ""
    initial_dose: str = ""
    titration: str = ""
    maintenance_dose: str = ""
    max_labeled_dose: str = ""
    administration_notes: str = ""
    provenance: ProvenanceRecord


class MedicationLabel(BaseModel):
    """Current FDA/DailyMed-style prescribing information.

    This is intentionally a structured shell. Real labels must be ingested from
    DailyMed SPL/FDA databases; placeholder fields should remain `EVIDENCE_GAP`
    if authoritative text has not been loaded.
    """

    identity: MedicationIdentity
    label_version: str = ""
    label_date: str | None = None
    indications: list[Indication] = Field(default_factory=list)
    contraindications: list[ProvenanceRecord] = Field(default_factory=list)
    boxed_warnings: list[ProvenanceRecord] = Field(default_factory=list)
    warnings_precautions: list[ProvenanceRecord] = Field(default_factory=list)
    adverse_reactions: list[ProvenanceRecord] = Field(default_factory=list)
    drug_interactions: list[ProvenanceRecord] = Field(default_factory=list)
    use_in_specific_populations: list[ProvenanceRecord] = Field(default_factory=list)
    dosing: list[LabeledDoseInfo] = Field(default_factory=list)
    pharmacology_text: list[ProvenanceRecord] = Field(default_factory=list)
    pharmacokinetics_text: list[ProvenanceRecord] = Field(default_factory=list)
    overdose: list[ProvenanceRecord] = Field(default_factory=list)


class PharmacologyModel(BaseModel):
    """Established and hypothesized pharmacology."""

    identity: MedicationIdentity
    primary_targets: list[str] = Field(default_factory=list)
    mechanism_established: str = ""  # e.g. "SERT inhibition"
    hypothesized_downstream: list[ProvenanceRecord] = Field(default_factory=list)
    active_metabolites: list[str] = Field(default_factory=list)
    half_life_hours: float | None = None
    time_to_steady_state_days: float | None = None
    protein_binding_percent: float | None = None
    metabolism_pathways: list[str] = Field(default_factory=list)
    enzyme_inhibition: list[str] = Field(default_factory=list)
    enzyme_induction: list[str] = Field(default_factory=list)
    transporters: list[str] = Field(default_factory=list)
    renal_hepatic_considerations: list[ProvenanceRecord] = Field(default_factory=list)
    provenance: ProvenanceRecord


class InteractionSeverity(str, Enum):
    CONTRAINDICATED = "CONTRAINDICATED"
    AVOID_MODIFY = "AVOID_MODIFY"
    MONITOR = "MONITOR"
    THEORETICAL = "THEORETICAL"


class DrugInteraction(BaseModel):
    """A structured drug-drug, drug-disease, or duplication interaction."""

    substance_a: ConceptReference
    substance_b: ConceptReference
    interaction_type: str  # drug-drug, drug-disease, duplication, etc.
    severity: InteractionSeverity
    mechanism: str = ""
    clinical_effect: str = ""
    management: str = ""
    provenance: ProvenanceRecord
