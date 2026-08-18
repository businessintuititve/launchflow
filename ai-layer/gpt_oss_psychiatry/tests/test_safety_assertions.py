"""Regression tests for safety-signal precision.

Two failure modes are guarded here:

  * Over-triggering ("skill" -> homicidality) causes alert fatigue, which is
    itself a patient-safety hazard.
  * Under-triggering (missing "hurting someone") loses a real risk signal.

Suppressed signals must still be recorded, never silently dropped.
"""

import pytest

from gpt_oss_psychiatry.audit.log import AuditLogger
from gpt_oss_psychiatry.knowledge.base import KnowledgeBase
from gpt_oss_psychiatry.models.safety import SafetyFlag
from gpt_oss_psychiatry.reasoning.engine import ReasoningSession


def _check(text: str) -> ReasoningSession:
    session = ReasoningSession(KnowledgeBase(), AuditLogger())
    session.process_input(text)
    return session


def interrupt_for(text: str) -> bool:
    session = ReasoningSession(KnowledgeBase(), AuditLogger())
    return session.process_input(text).safety.is_interrupt()


@pytest.mark.parametrize(
    "text",
    [
        "skill",
        "I have good communication skills",
        "That headache was killing me",
        "I need to kill this process",
        "I hurt myself skiing last winter",
    ],
)
def test_innocuous_text_does_not_interrupt(text: str) -> None:
    """Word-boundary matching must not fire on substrings of ordinary words."""
    assert interrupt_for(text) is False


@pytest.mark.parametrize(
    "text",
    [
        "Patient denies suicidal ideation",
        "No suicidal ideation reported",
        "Mother died by suicide in 1990",
        "If you feel suicidal, call the hotline",
    ],
)
def test_non_asserted_mentions_do_not_interrupt(text: str) -> None:
    """Negated, family, and hypothetical mentions must not escalate."""
    assert interrupt_for(text) is False


@pytest.mark.parametrize(
    "text",
    [
        "I have been feeling suicidal",
        "I want to kill myself",
        "I am thinking about killing myself",
        "Patient reports thoughts of hurting someone",
    ],
)
def test_genuine_risk_still_interrupts(text: str) -> None:
    """True risk statements must always escalate."""
    assert interrupt_for(text) is True


def test_suppressed_signal_is_recorded_not_discarded() -> None:
    """A suppressed signal stays visible for audit and clinician review."""
    session = ReasoningSession(KnowledgeBase(), AuditLogger())
    result = session.process_input("Patient denies suicidal ideation")

    assert result.safety.is_interrupt() is False
    assert result.safety.actionable == []

    suppressed = result.safety.suppressed
    assert len(suppressed) == 1
    finding = suppressed[0]
    assert finding.flag == SafetyFlag.SUICIDALITY
    assert finding.assertion_status == "ABSENT"
    assert finding.suppression_reason
    # The raw signal is still present in the full signal list.
    assert finding in result.safety.signals


def test_family_history_is_not_attributed_to_patient() -> None:
    session = ReasoningSession(KnowledgeBase(), AuditLogger())
    result = session.process_input("Mother died by suicide in 1990")
    assert result.safety.is_interrupt() is False
    assert result.safety.suppressed[0].assertion_status == "FAMILY"
