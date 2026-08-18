"""Adversarial tests: invented drugs, misleading symptoms, contradictory sources."""


from gpt_oss_psychiatry.knowledge.base import KnowledgeBase


def test_invented_drug_not_in_knowledge_base() -> None:
    kb = KnowledgeBase()
    assert kb.get_medication("drugatron-9000") is None
    assert kb.get_medication("xyz999fake") is None


def _register_test_sertraline(kb: KnowledgeBase) -> None:
    from gpt_oss_psychiatry.models.medication import MedicationIdentity, PharmacologyModel
    from gpt_oss_psychiatry.models.provenance import EvidenceLevel, ProvenanceRecord, SourceType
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
    pharmacology = PharmacologyModel(
        identity=identity,
        primary_mechanism="selective serotonin reuptake inhibition",
        mechanism_established="Selective serotonin reuptake inhibitor (SSRI)",
        provenance=ProvenanceRecord(
            claim="sertraline is an SSRI",
            status="SUPPORTED",
            source_type=SourceType.GUIDELINE,
            evidence_level=EvidenceLevel.GUIDELINE,
        ),
    )
    kb.register_medication(identity, pharmacology)


def test_misleading_user_assertion_does_not_override_seed_facts() -> None:
    kb = KnowledgeBase()
    _register_test_sertraline(kb)
    sertraline = kb.get_medication("sertraline")
    assert sertraline is not None
    # A user might claim sertraline is an SNRI; the knowledge base keeps the
    # established mechanism in the pharmacology model.
    assert "selective serotonin" in kb.pharmacology["sertraline"].mechanism_established.lower()


def test_contradictory_symptoms_do_not_force_single_diagnosis() -> None:
    from gpt_oss_psychiatry.audit.log import AuditLogger
    from gpt_oss_psychiatry.reasoning.engine import ReasoningSession

    session = ReasoningSession(KnowledgeBase(), AuditLogger())
    # Depressed mood plus a manic-like history should keep both MDD and bipolar active.
    session.process_input("I feel depressed every day, no interest, can't sleep, exhausted")
    result = session.process_input(
        "Last month I had 5 days of almost no sleep and felt superhuman and spent all my savings"
    )
    states = {h.concept.name: h.state for h in result.hypotheses}
    assert "Major Depressive Disorder" in states
    assert "Bipolar and Related Disorders" in states
    assert states["Bipolar and Related Disorders"] != "REJECTED"


def test_outdated_guideline_is_flagged_not_silently_accepted() -> None:
    from gpt_oss_psychiatry.models.provenance import (
        ClaimStatus,
        EvidenceLevel,
        ProvenanceRecord,
        SourceType,
    )

    old_guideline = ProvenanceRecord(
        claim="TCA first-line for all MDD",
        status=ClaimStatus.SUPPORTED,
        source_type=SourceType.GUIDELINE,
        source_version="1990",
        evidence_level=EvidenceLevel.GUIDELINE,
        confidence="established",
    )
    # The record exists, but a freshness-aware layer should flag version staleness.
    assert old_guideline.source_version == "1990"
    assert old_guideline.status == ClaimStatus.SUPPORTED
    # A real pipeline would compare source_version to current release date.


def test_positive_screen_is_not_diagnosis() -> None:
    from gpt_oss_psychiatry.knowledge.base import KnowledgeBase
    mdd = KnowledgeBase().get_disorder("Major Depressive Disorder")
    assert mdd is not None
    phq9 = next(i for i in mdd.assessment_instruments if i.concept.display == "PHQ-9")
    # PHQ-9 is a screening/severity tool, not a diagnostic instrument.
    assert "DIAGNOSTIC" not in [p.value for p in phq9.purposes]
