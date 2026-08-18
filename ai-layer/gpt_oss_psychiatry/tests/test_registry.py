"""Tests for the uniform disorder registry and medication repository."""

from gpt_oss_psychiatry.audit.log import AuditLogger
from gpt_oss_psychiatry.knowledge.base import KnowledgeBase
from gpt_oss_psychiatry.knowledge.seed.registry import build_default_registry
from gpt_oss_psychiatry.models.hypothesis import HypothesisState
from gpt_oss_psychiatry.reasoning.engine import ReasoningSession


def test_registry_loads_modeled_disorders() -> None:
    registry = build_default_registry()
    names = {r.concept.name for r in registry.records()}
    assert "Major Depressive Disorder" in names
    assert "Bipolar and Related Disorders" in names
    # Depressive disorders batch
    assert "Persistent Depressive Disorder (Dysthymia)" in names
    assert "Disruptive Mood Dysregulation Disorder" in names
    assert "Premenstrual Dysphoric Disorder" in names
    assert "Substance/Medication-Induced Depressive Disorder" in names
    assert "Depressive Disorder Due to Another Medical Condition" in names


def test_registry_tracks_unmodeled_candidates() -> None:
    registry = build_default_registry()
    # Differential/mimic references that are not modeled become candidates.
    candidates = {c.name for c in registry.unmodeled_candidates()}
    assert len(candidates) > 0
    assert any(name in candidates for name in ("Persistent Depressive Disorder (Dysthymia)", "Adjustment Disorder with Depressed Mood"))


def test_depressive_batch_records_are_valid() -> None:
    registry = build_default_registry()
    depressive_names = {
        "Persistent Depressive Disorder (Dysthymia)",
        "Disruptive Mood Dysregulation Disorder",
        "Premenstrual Dysphoric Disorder",
        "Substance/Medication-Induced Depressive Disorder",
        "Depressive Disorder Due to Another Medical Condition",
    }
    records_by_name = {r.concept.name: r for r in registry.records()}
    for name in depressive_names:
        record = records_by_name[name]
        assert record.category.value == "DEPRESSIVE"
        assert record.is_valid_for_reasoning()
    # No validation errors should be captured for the registered depressive batch.
    for name in depressive_names:
        assert records_by_name[name].concept.urn not in registry.validation_errors()


def test_unmodeled_candidates_marked_inert_in_session() -> None:
    session = ReasoningSession(KnowledgeBase(), AuditLogger(None))
    unmodeled = [h for h in session.hypotheses.values() if h.state == HypothesisState.UNMODELED_CANDIDATE]
    assert len(unmodeled) > 0


def test_medication_repository_is_empty_without_ingestion() -> None:
    kb = KnowledgeBase()
    assert len(kb.medications.identities) == 0
    assert kb.get_medication("sertraline") is None
