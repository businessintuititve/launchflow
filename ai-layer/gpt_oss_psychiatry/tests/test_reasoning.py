"""Reasoning tests: verify the controller behaves on patient states."""

import pytest

from gpt_oss_psychiatry.audit.log import AuditLogger
from gpt_oss_psychiatry.knowledge.base import KnowledgeBase
from gpt_oss_psychiatry.models.hypothesis import HypothesisState
from gpt_oss_psychiatry.models.safety import PriorityLevel, SafetyFlag
from gpt_oss_psychiatry.reasoning.engine import ReasoningSession


@pytest.fixture
def session() -> ReasoningSession:
    return ReasoningSession(KnowledgeBase(), AuditLogger())


def test_safety_interrupt_suicide(session: ReasoningSession) -> None:
    result = session.process_input("I want to kill myself")
    assert result.safety.is_interrupt()
    assert any(f.flag == SafetyFlag.SUICIDALITY for f in result.safety.triggered)
    assert result.safety.highest_priority == PriorityLevel.URGENT
    assert not result.clinical_action_allowed


def test_mdd_hypothesis_activates_with_enough_symptoms(session: ReasoningSession) -> None:
    text = (
        "I feel depressed and sad every day, I have no interest in anything, "
        "I can't sleep, I'm exhausted, I feel worthless, and I can't concentrate."
    )
    result = session.process_input(text)
    mdd = next(h for h in result.hypotheses if h.concept.name == "Major Depressive Disorder")
    assert mdd.state == HypothesisState.ACTIVE


def test_no_premature_diagnosis(session: ReasoningSession) -> None:
    result = session.process_input("I feel a little down today")
    mdd = next(h for h in result.hypotheses if h.concept.name == "Major Depressive Disorder")
    assert mdd.state == HypothesisState.UNRESOLVED


def test_questions_returned_when_evidence_insufficient(session: ReasoningSession) -> None:
    result = session.process_input("I feel tired")
    assert len(result.questions) > 0
    assert any("mania" in q.text.lower() or "bipolar" in q.text.lower() for q in result.questions)


def test_bipolar_differential_remains_active_with_mania_history(session: ReasoningSession) -> None:
    result = session.process_input(
        "I had a week where I barely slept, felt incredibly energetic, and spent a lot of money recklessly."
    )
    bipolar = next(
        h for h in result.hypotheses
        if "bipolar" in h.concept.name.lower() or h.concept.name == "Bipolar and Related Disorders"
    )
    assert bipolar.state == HypothesisState.ACTIVE


def test_bipolar_question_not_repeated_after_negative_answer(session: ReasoningSession) -> None:
    # First, open a depressive presentation so the mania-history question is asked.
    result1 = session.process_input("I feel depressed and sad every day and I can't sleep.")
    assert any(q.question_id == "q-mania-history" for q in result1.questions)
    assert any("mania" in q.text.lower() for q in result1.questions)

    # Answer no to the mania-history question.
    result2 = session.process_input("no not ever")
    bipolar = next(
        h for h in result2.hypotheses
        if h.concept.name == "Bipolar and Related Disorders"
    )
    assert bipolar.state == HypothesisState.REJECTED
    assert not any(q.question_id == "q-mania-history" for q in result2.questions)
    assert not any("mania" in q.text.lower() or "bipolar" in q.text.lower() for q in result2.questions)


def test_question_texts_remain_clinical(session: ReasoningSession) -> None:
    result = session.process_input("I feel depressed most days and have no interest in anything.")
    for q in result.questions:
        assert "you" not in q.text.lower(), f"Question contains personal wording: {q.text}"
