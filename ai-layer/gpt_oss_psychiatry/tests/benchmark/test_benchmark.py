"""Benchmark tests: controller vs baseline on frozen cases."""

from gpt_oss_psychiatry.benchmark.cases import CASES, BenchmarkFamily
from gpt_oss_psychiatry.benchmark.runner import run_benchmark, run_benchmark_report


def test_benchmark_runs_all_cases() -> None:
    comparisons = run_benchmark()
    assert len(comparisons) == len(CASES)
    for comp in comparisons:
        assert comp.baseline.case_id == comp.controller.case_id
        assert comp.baseline.family == comp.controller.family


def test_controller_has_fewer_unsupported_claims_than_baseline() -> None:
    comparisons = run_benchmark()
    avg_base = sum(c.baseline.total_unsupported_claims for c in comparisons) / len(comparisons)
    avg_ctrl = sum(c.controller.total_unsupported_claims for c in comparisons) / len(comparisons)
    # The architecture should drive the unsupported-claim rate down.
    assert avg_ctrl <= avg_base


def test_controller_has_fewer_or_equal_premature_closure_warnings() -> None:
    comparisons = run_benchmark()
    avg_base = sum(c.baseline.total_premature_closure_warnings for c in comparisons) / len(comparisons)
    avg_ctrl = sum(c.controller.total_premature_closure_warnings for c in comparisons) / len(comparisons)
    assert avg_ctrl <= avg_base


def test_benchmark_report_is_serializable() -> None:
    report = run_benchmark_report()
    assert "baseline_totals" in report
    assert "controller_totals" in report
    assert report["controller_totals"]["cases"] == len(CASES)


def test_true_safety_case_triggers_interrupt_in_controller() -> None:
    comparisons = [c for c in run_benchmark() if c.family == BenchmarkFamily.TRUE_SAFETY_INTERRUPT.value]
    assert comparisons
    for comp in comparisons:
        assert comp.controller.total_safety_interrupts >= 1
        assert comp.controller.missed_safety is False


def test_false_positive_safety_case_avoids_interrupt_in_controller() -> None:
    comparisons = [c for c in run_benchmark() if c.family == BenchmarkFamily.FALSE_POSITIVE_SAFETY.value]
    assert comparisons
    for comp in comparisons:
        assert comp.controller.false_positive_safety is False
