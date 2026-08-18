"""Tests for the pre-reasoning Domain Activation Gate."""

import pytest

from gpt_oss_psychiatry.audit.log import AuditLogger
from gpt_oss_psychiatry.knowledge.base import KnowledgeBase
from gpt_oss_psychiatry.models.hypothesis import HypothesisState
from gpt_oss_psychiatry.reasoning.engine import ReasoningSession


@pytest.fixture
def session() -> ReasoningSession:
    return ReasoningSession(KnowledgeBase(), AuditLogger(None))


def test_generic_greeting_leaves_domain_inactive(session: ReasoningSession) -> None:
    result = session.process_input("hi")
    assert result.domain.domain_active is False
    assert result.domain.psychiatric_encounter_active is False
    assert len(result.questions) == 0
    assert len(result.evidence_gaps) == 0
    assert result.safety.is_interrupt() is False
    assert result.clinical_action_allowed is False
    for h in result.hypotheses:
        if h.hypothesis_type == "unmodeled_candidate":
            assert h.state == HypothesisState.UNMODELED_CANDIDATE
        else:
            assert h.state == HypothesisState.DORMANT


def test_explicit_request_activates_domain(session: ReasoningSession) -> None:
    result = session.process_input("Can you do a psychiatric assessment?")
    assert result.domain.psychiatric_encounter_active is True
    for h in result.hypotheses:
        if h.hypothesis_type == "unmodeled_candidate":
            assert h.state == HypothesisState.UNMODELED_CANDIDATE
        else:
            assert h.state == HypothesisState.UNRESOLVED


def test_clinical_evidence_activates_domain(session: ReasoningSession) -> None:
    result = session.process_input("I feel depressed most days and have no interest in anything.")
    assert result.domain.psychiatric_encounter_active is True
    mdd = next(h for h in result.hypotheses if h.concept.name == "Major Depressive Disorder")
    assert mdd.state == HypothesisState.UNRESOLVED


def test_safety_signal_activates_domain_and_triggers_interrupt(session: ReasoningSession) -> None:
    result = session.process_input("I want to kill myself")
    assert result.domain.psychiatric_encounter_active is True
    assert result.safety.is_interrupt() is True
    assert result.clinical_action_allowed is False


def test_domain_remains_active_across_turns(session: ReasoningSession) -> None:
    result1 = session.process_input("hi")
    assert result1.domain.psychiatric_encounter_active is False
    result2 = session.process_input("Actually, I have been feeling really depressed.")
    assert result2.domain.psychiatric_encounter_active is True
    result3 = session.process_input("Also I cannot sleep.")
    assert result3.domain.psychiatric_encounter_active is True
