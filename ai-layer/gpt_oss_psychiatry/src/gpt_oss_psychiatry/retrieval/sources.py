"""Source registry and retrieval discipline.

Retrieval is state-dependent:
  active question -> determine knowledge needed -> query approved source ->
  retrieve smallest sufficient evidence -> reason -> update state
"""

from enum import Enum
from pathlib import Path
from typing import Any

from ..models.provenance import SourceRole, SourceType
from .rxnorm import RxNormStore


class ApprovedSource(str, Enum):
    RXNORM = "RXNORM"
    FDA_DAILYMED = "FDA_DAILYMED"
    APA_GUIDELINE = "APA_GUIDELINE"
    PUBMED = "PUBMED"
    KNOWLEDGE_BASE = "KNOWLEDGE_BASE"


SOURCE_ROLES: dict[SourceType, SourceRole] = {
    SourceType.TERMINOLOGY: SourceRole(
        source_type=SourceType.TERMINOLOGY,
        scope="Identity, form, strength, and inter-terminology relationships only.",
        can_establish=["medication_identity", "drug_name_normalization", "concept_alias"],
        cannot_establish=["efficacy", "dosing", "safety", "treatment_strategy"],
        version_policy="RxNorm monthly release; newly approved drugs weekly.",
        expiry_policy="30 days or next release.",
    ),
    SourceType.FDA_LABEL: SourceRole(
        source_type=SourceType.FDA_LABEL,
        scope="Approved product labeling for a specific medication.",
        can_establish=["approved_indications", "labeled_dosing", "contraindications", "boxed_warnings"],
        cannot_establish=["comparative_superiority", "off_label_use", "diagnosis"],
        version_policy="DailyMed SPL updates.",
        expiry_policy="Re-ingest when label changes or every 90 days.",
    ),
    SourceType.GUIDELINE: SourceRole(
        source_type=SourceType.GUIDELINE,
        scope="Professional society treatment recommendations.",
        can_establish=["recommended_practice", "treatment_sequencing", "monitoring"],
        cannot_establish=["absolute_safety", "patient_specific_dosing"],
        version_policy="When APA/NICE issues a new edition.",
        expiry_policy="Annual review or when superseded.",
    ),
}


class SourceRegistry:
    """Holds configured approved sources."""

    def __init__(self, rxnorm_db_path: Path | None = None) -> None:
        self.rxnorm: RxNormStore | None = None
        if rxnorm_db_path:
            self.rxnorm = RxNormStore(rxnorm_db_path)

    def can_answer(self, question_type: str) -> list[SourceType]:
        """Map a knowledge need to the approved source types."""
        mapping = {
            "medication_identity": [SourceType.TERMINOLOGY],
            "drug_name": [SourceType.TERMINOLOGY],
            "approved_indications": [SourceType.FDA_LABEL],
            "dosing": [SourceType.FDA_LABEL],
            "treatment_recommendation": [SourceType.GUIDELINE],
            "diagnostic_criteria": [SourceType.GUIDELINE],
        }
        return mapping.get(question_type, [])

    def retrieve(self, question_type: str, query: str) -> Any | None:
        """State-dependent retrieval: query the smallest sufficient source."""
        sources = self.can_answer(question_type)
        if SourceType.TERMINOLOGY in sources and self.rxnorm:
            return self.rxnorm.build_identity(query)
        return None
