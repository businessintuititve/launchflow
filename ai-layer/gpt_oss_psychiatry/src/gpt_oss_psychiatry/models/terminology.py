"""Controlled terminology references (RxNorm, SNOMED CT, ICD, LOINC, etc.)."""

from enum import Enum

from pydantic import BaseModel, Field


class TerminologySystem(str, Enum):
    """Supported controlled vocabularies."""

    RXNORM = "RXNORM"
    SNOMED_CT = "SNOMED_CT"
    ICD10CM = "ICD10CM"
    ICD11 = "ICD11"
    LOINC = "LOINC"
    DSM5 = "DSM5"
    DSM5_TR = "DSM5_TR"
    APA = "APA"
    CUSTOM = "CUSTOM"


class ConceptReference(BaseModel):
    """A normalized pointer to a clinical concept.

    This prevents "Zoloft", "sertraline", and "sertraline HCl" from becoming
    separate reasoning objects.
    """

    system: TerminologySystem
    code: str
    name: str
    display: str = ""
    version: str = ""
    aliases: list[str] = Field(default_factory=list)

    def __str__(self) -> str:
        return f"{self.system.value}:{self.code} ({self.display or self.name})"

    @property
    def urn(self) -> str:
        return f"urn:{self.system.value.lower()}:{self.code}"
