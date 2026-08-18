"""Optional DailyMed SPL ingestion tests (skip if the SPL DB is absent)."""

from pathlib import Path

import pytest

from gpt_oss_psychiatry.knowledge.base import KnowledgeBase

SPL_DB = Path.home() / ".local/share/gpt-oss-psychiatry/dailymed_spl.db"


def _register_test_psychiatric_meds(kb: KnowledgeBase) -> None:
    from gpt_oss_psychiatry.models.medication import MedicationIdentity
    from gpt_oss_psychiatry.models.provenance import EvidenceLevel, ProvenanceRecord, SourceType
    from gpt_oss_psychiatry.models.terminology import ConceptReference, TerminologySystem

    for name, rxcui in (("sertraline", "36437"), ("fluoxetine", "4493")):
        identity = MedicationIdentity(
            name=name,
            rxcui=rxcui,
            tty="IN",
            ingredient=ConceptReference(
                system=TerminologySystem.RXNORM,
                code=f"RXNORM:{rxcui}",
                name=name,
                display=name,
            ),
            provenance=ProvenanceRecord(
                claim=f"{name} identity",
                status="SUPPORTED",
                source_type=SourceType.TERMINOLOGY,
                evidence_level=EvidenceLevel.TERMINOLOGY_ONLY,
            ),
        )
        kb.register_medication(identity, None)  # type: ignore[arg-type]


@pytest.mark.skipif(not SPL_DB.exists(), reason="DailyMed SPL database not built")
def test_dailymed_labels_load_for_psychiatric_meds() -> None:
    kb = KnowledgeBase()
    _register_test_psychiatric_meds(kb)
    count = kb.load_dailymed_labels(SPL_DB)
    assert count > 0
    assert "sertraline" in kb.labels or "fluoxetine" in kb.labels
    for _name, labels in kb.labels.items():
        for label in labels:
            assert label.identity.provenance.source_type.value == "FDA_LABEL"
            assert label.identity.provenance.evidence_level.value == "REGULATORY"
