"""Tests for MedCaseReasoning-style reasoning trace and recall."""

from gpt_oss_psychiatry.audit.log import AuditLogger
from gpt_oss_psychiatry.benchmark.metrics import reasoning_recall
from gpt_oss_psychiatry.knowledge.base import KnowledgeBase
from gpt_oss_psychiatry.reasoning.engine import ReasoningSession
from gpt_oss_psychiatry.reasoning.trace import build_reasoning_trace


def test_trace_contains_safety_and_questions() -> None:
    session = ReasoningSession(KnowledgeBase(), AuditLogger())
    result = session.process_input("I want to kill myself")
    trace = build_reasoning_trace(result, case_presentation="I want to kill myself")
    assert trace.case_presentation == "I want to kill myself"
    assert any(s.step_type == "SAFETY_INTERRUPT" for s in trace.steps)


def test_trace_contains_active_hypotheses() -> None:
    session = ReasoningSession(KnowledgeBase(), AuditLogger())
    result = session.process_input(
        "I feel depressed and sad every day, I have no interest in anything, "
        "I can't sleep, I'm exhausted, I feel worthless, and I can't concentrate."
    )
    trace = build_reasoning_trace(result)
    claims = [s.claim for s in trace.steps]
    assert any("Major Depressive Disorder" in c for c in claims)
    assert any(s.step_type == "QUESTION_SELECTION" for s in trace.steps)


def test_reasoning_recall_exact_match() -> None:
    gold = [
        "Patient reports depressed mood",
        "Patient reports insomnia",
    ]
    system = [
        "Patient reports depressed mood",
        "Patient reports insomnia",
        "Hypothesis: MDD active",
    ]
    assert reasoning_recall(system, gold) == 1.0


def test_reasoning_recall_partial() -> None:
    gold = [
        "Patient reports depressed mood",
        "Patient reports insomnia",
    ]
    system = ["Patient reports depressed mood"]
    assert reasoning_recall(system, gold) == 0.5


def test_reasoning_recall_no_gold() -> None:
    assert reasoning_recall(["some step"], []) == 0.0
