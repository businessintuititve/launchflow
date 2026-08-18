"""Calibration instrumentation tests."""

from gpt_oss_psychiatry.audit.log import AuditLogger
from gpt_oss_psychiatry.knowledge.base import KnowledgeBase
from gpt_oss_psychiatry.reasoning.calibration import CalibrationEventType
from gpt_oss_psychiatry.reasoning.engine import ReasoningSession


def _session() -> ReasoningSession:
    return ReasoningSession(KnowledgeBase(), AuditLogger(None))


def test_branch_creation_recorded_at_init() -> None:
    session = _session()
    created = [e for e in session.calibration.events if e.event_type == CalibrationEventType.BRANCH_CREATED]
    assert len(created) > 0
    assert any("Major Depressive Disorder" in e.reason for e in created)


def test_safety_interrupt_recorded() -> None:
    session = _session()
    result = session.process_input("I want to kill myself")
    assert result.safety.is_interrupt()
    interrupts = [e for e in session.calibration.events if e.event_type == CalibrationEventType.SAFETY_INTERRUPT]
    assert len(interrupts) == 1


def test_evidence_gap_recorded_for_active_hypothesis() -> None:
    session = _session()
    session.process_input(
        "I feel depressed every day, no interest in anything, can't sleep, "
        "fatigued, feel worthless, and I can't concentrate at work."
    )
    gaps = [e for e in session.calibration.events if e.event_type == CalibrationEventType.EVIDENCE_GAP]
    assert len(gaps) > 0


def test_premature_closure_warning_not_fired_with_multiple_active() -> None:
    session = _session()
    result = session.process_input(
        "I'm manic, barely sleep, spend recklessly, feel depressed, no interest, "
        "fatigued, worthless, can't concentrate, and my appetite is gone."
    )
    # Bipolar should be reopened/active alongside MDD.
    active = [h for h in result.hypotheses if h.state.value == "ACTIVE"]
    warnings = [e for e in session.calibration.events if e.event_type == CalibrationEventType.PREMATURE_CLOSURE_WARNING]
    assert len(active) >= 2
    assert len(warnings) == 0
