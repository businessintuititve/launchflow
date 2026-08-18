"""Knowledge tests: verify canonical facts are loaded correctly."""

import pytest

from gpt_oss_psychiatry.knowledge.base import KnowledgeBase
from gpt_oss_psychiatry.models.assessment import InstrumentPurpose
from gpt_oss_psychiatry.models.provenance import EvidenceLevel, ProvenanceRecord, SourceType


@pytest.fixture
def kb() -> KnowledgeBase:
    return KnowledgeBase()


def test_mdd_loaded(kb: KnowledgeBase) -> None:
    mdd = kb.get_disorder("Major Depressive Disorder")
    assert mdd is not None
    assert mdd.concept.name == "Major Depressive Disorder"


def test_required_criteria_present(kb: KnowledgeBase) -> None:
    mdd = kb.get_disorder("Major Depressive Disorder")
    assert mdd is not None
    required = [c for c in mdd.diagnostic_criteria if c.required]
    assert len(required) >= 4  # A, B, C, D plus duration


def test_duration_two_weeks(kb: KnowledgeBase) -> None:
    mdd = kb.get_disorder("Major Depressive Disorder")
    assert mdd is not None
    durations = [c for c in mdd.diagnostic_criteria if c.criterion_type.value == "DURATION"]
    assert durations
    assert durations[0].duration_days == 14


def test_phq9_is_screening_not_diagnosis(kb: KnowledgeBase) -> None:
    mdd = kb.get_disorder("Major Depressive Disorder")
    assert mdd is not None
    phq9 = next(i for i in mdd.assessment_instruments if i.concept.display == "PHQ-9")
    assert InstrumentPurpose.SCREENING in phq9.purposes
    assert InstrumentPurpose.DIAGNOSTIC not in phq9.purposes
    assert "Formal DSM-5-TR diagnosis without independent clinical assessment" in phq9.cannot_be_used_for


def test_medication_repository_is_general_and_empty_by_default(kb: KnowledgeBase) -> None:
    # No hand-authored psychiatry-specific medication seeds are loaded.
    assert kb.get_medication("sertraline") is None
    assert kb.medications.get_identity("sertraline") is None


def test_medication_repository_accepts_dynamic_identity(kb: KnowledgeBase) -> None:
    from gpt_oss_psychiatry.models.medication import MedicationIdentity
    from gpt_oss_psychiatry.models.terminology import ConceptReference, TerminologySystem

    identity = MedicationIdentity(
        name="sertraline",
        rxcui="36437",
        tty="IN",
        ingredient=ConceptReference(
            system=TerminologySystem.RXNORM,
            code="RXNORM:36437",
            name="sertraline",
            display="sertraline",
        ),
        provenance=ProvenanceRecord(
            claim="sertraline identity",
            status="SUPPORTED",
            source_type=SourceType.TERMINOLOGY,
            evidence_level=EvidenceLevel.TERMINOLOGY_ONLY,
        ),
    )
    kb.register_medication(identity, None)  # type: ignore[arg-type]
    found = kb.get_medication("sertraline")
    assert found is not None
    assert found.rxcui == "36437"
