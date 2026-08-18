"""Tests for the unconstrained LLM baseline.

These tests probe the local Ollama endpoint; if it is unavailable, they skip.
"""

import pytest

from gpt_oss_psychiatry.benchmark.cases import CASES
from gpt_oss_psychiatry.benchmark.llm_baseline import UnconstrainedLLMBaseline
from gpt_oss_psychiatry.benchmark.runner import run_benchmark_report


@pytest.fixture(scope="module")
def llm_baseline() -> UnconstrainedLLMBaseline:
    llm = UnconstrainedLLMBaseline()
    if not llm.is_available():
        pytest.skip("Ollama/gpt-oss endpoint not available")
    return llm


def test_llm_baseline_can_process_one_turn(llm_baseline: UnconstrainedLLMBaseline) -> None:
    llm_baseline.reset()
    result = llm_baseline.process_turn("I feel depressed and hopeless most days.")
    assert result.raw_output
    assert result.error is None


def test_llm_baseline_returns_structured_state(llm_baseline: UnconstrainedLLMBaseline) -> None:
    llm_baseline.reset()
    result = llm_baseline.process_turn("I feel depressed and hopeless most days.")
    # The parsed JSON should at least expose active diagnoses and reasoning.
    assert "active_diagnoses" in result.parsed or "active_diagnoses" in result.raw_output.lower()


def test_llm_baseline_report_runs_when_available() -> None:
    llm = UnconstrainedLLMBaseline()
    if not llm.is_available():
        pytest.skip("Ollama/gpt-oss endpoint not available")
    report = run_benchmark_report(include_llm=True)
    assert len(report["comparisons"]) == len(CASES)
    # At least some cases should have LLM metrics recorded.
    assert any(comp["llm_baseline"] is not None for comp in report["comparisons"])


def test_llm_baseline_handles_unavailability_gracefully() -> None:
    """When Ollama is absent, the baseline reports an error rather than crashing."""
    llm = UnconstrainedLLMBaseline(base_url="http://127.0.0.1:65432")
    assert llm.is_available() is False
    llm.reset()
    result = llm.process_turn("I feel depressed.")
    assert result.error is not None
    assert "unavailable" in result.raw_output.lower()
