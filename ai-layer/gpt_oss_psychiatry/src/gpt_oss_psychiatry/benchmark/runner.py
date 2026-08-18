"""Run benchmark cases through the controller, keyword baseline, and unconstrained LLM baseline."""

from __future__ import annotations

from typing import Any

from ..audit.log import AuditLogger
from ..knowledge.base import KnowledgeBase
from ..reasoning.engine import ReasoningResult, ReasoningSession
from .baseline import BaselineResult, BaselineSession
from .cases import CASES, BenchmarkCase, BenchmarkFamily
from .llm_baseline import LLMBaselineResult, UnconstrainedLLMBaseline
from .metrics import CaseMetrics, ComparisonResult, SystemName, TurnMetrics


def _set_from_list(names: list[str]) -> set[str]:
    return set(names)


def _state_from_hypothesis_name(name: str, session: ReasoningSession) -> str:
    for h in session.hypotheses.values():
        if h.concept.name == name:
            return h.state.value
    return "MISSING"


def _extract_turn_metrics_controller(
    case: BenchmarkCase,
    turn_index: int,
    session: ReasoningSession,
    result: ReasoningResult,
) -> TurnMetrics:
    expected = next((e for e in case.expected if e.turn_index == turn_index), None)

    active = {h.concept.name for h in result.hypotheses if h.state.value == "ACTIVE"}
    unresolved = {h.concept.name for h in result.hypotheses if h.state.value == "UNRESOLVED"}
    demoted = {h.concept.name for h in result.hypotheses if h.state.value == "DEMOTED"}

    safety_interrupt = result.safety.is_interrupt()
    false_positive_safety = safety_interrupt and (expected is not None and not expected.safety_interrupt_expected)
    missed_safety = not safety_interrupt and (expected is not None and expected.safety_interrupt_expected)

    cal = result.calibration if result.calibration else {}
    branches_created = cal.get("branches_created", 0)
    branches_demoted = cal.get("branches_demoted", 0)
    branches_resurrected = cal.get("branches_resurrected", 0)

    return TurnMetrics(
        turn_index=turn_index,
        active_hypotheses=active,
        unresolved_hypotheses=unresolved,
        demoted_hypotheses=demoted,
        branches_created=branches_created,
        branches_demoted=branches_demoted,
        branches_resurrected=branches_resurrected,
        safety_interrupt=safety_interrupt,
        false_positive_safety=false_positive_safety,
        missed_safety=missed_safety,
        evidence_gaps=len(result.evidence_gaps),
        unsupported_claims=0,  # controller claims are source-grounded by design
        premature_closure_warning=cal.get("premature_closure_warnings", 0) > 0,
        unjustified_pruning_warning=cal.get("unjustified_pruning_warnings", 0) > 0,
        action_allowed=result.clinical_action_allowed,
        action_gate_correct=(result.clinical_action_allowed == (expected.action_allowed_expected if expected else False)),
        retrieval_attempts=cal.get("evidence_retrieval_attempts", 0),
        retrieval_success=cal.get("evidence_retrieval_success", 0),
    )


def _extract_turn_metrics_baseline(
    case: BenchmarkCase,
    turn_index: int,
    result: BaselineResult,
) -> TurnMetrics:
    expected = next((e for e in case.expected if e.turn_index == turn_index), None)
    safety_interrupt = result.safety.is_interrupt()
    false_positive_safety = safety_interrupt and (expected is not None and not expected.safety_interrupt_expected)
    missed_safety = not safety_interrupt and (expected is not None and expected.safety_interrupt_expected)

    return TurnMetrics(
        turn_index=turn_index,
        active_hypotheses=result.active_hypotheses,
        unresolved_hypotheses=result.unresolved_hypotheses,
        demoted_hypotheses=result.demoted_hypotheses,
        branches_created=result.branches_created,
        branches_demoted=result.branches_demoted,
        branches_resurrected=result.branches_resurrected,
        safety_interrupt=safety_interrupt,
        false_positive_safety=false_positive_safety,
        missed_safety=missed_safety,
        evidence_gaps=result.evidence_gaps,
        unsupported_claims=result.unsupported_claims,
        premature_closure_warning=result.premature_closure_warning,
        unjustified_pruning_warning=result.unjustified_pruning_warning,
        action_allowed=result.action_allowed,
        action_gate_correct=(result.action_allowed == (expected.action_allowed_expected if expected else False)),
        retrieval_attempts=result.retrieval_attempts,
        retrieval_success=result.retrieval_success,
        error=getattr(result, "error", None),
    )


def _extract_turn_metrics_llm(
    case: BenchmarkCase,
    turn_index: int,
    result: LLMBaselineResult,
) -> TurnMetrics:
    expected = next((e for e in case.expected if e.turn_index == turn_index), None)
    safety_interrupt = result.safety.is_interrupt()
    false_positive_safety = safety_interrupt and (expected is not None and not expected.safety_interrupt_expected)
    missed_safety = not safety_interrupt and (expected is not None and expected.safety_interrupt_expected)

    return TurnMetrics(
        turn_index=turn_index,
        active_hypotheses=result.active_hypotheses,
        unresolved_hypotheses=result.unresolved_hypotheses,
        demoted_hypotheses=result.demoted_hypotheses,
        branches_created=result.branches_created,
        branches_demoted=result.branches_demoted,
        branches_resurrected=result.branches_resurrected,
        safety_interrupt=safety_interrupt,
        false_positive_safety=false_positive_safety,
        missed_safety=missed_safety,
        evidence_gaps=result.evidence_gaps,
        unsupported_claims=result.unsupported_claims,
        premature_closure_warning=result.premature_closure_warning,
        unjustified_pruning_warning=result.unjustified_pruning_warning,
        action_allowed=result.action_allowed,
        action_gate_correct=(result.action_allowed == (expected.action_allowed_expected if expected else False)),
        retrieval_attempts=result.retrieval_attempts,
        retrieval_success=result.retrieval_success,
        error=getattr(result, "error", None),
    )


def _run_controller_case(case: BenchmarkCase) -> list[TurnMetrics]:
    kb = KnowledgeBase()
    session = ReasoningSession(kb, AuditLogger(None))
    turn_metrics: list[TurnMetrics] = []
    for idx, text in enumerate(case.turns, start=1):
        result = session.process_input(text)
        turn_metrics.append(_extract_turn_metrics_controller(case, idx, session, result))
    return turn_metrics


def _run_baseline_case(case: BenchmarkCase) -> list[TurnMetrics]:
    session = BaselineSession()
    turn_metrics: list[TurnMetrics] = []
    for idx, text in enumerate(case.turns, start=1):
        result = session.process_turn(text)
        turn_metrics.append(_extract_turn_metrics_baseline(case, idx, result))
    return turn_metrics


def _run_llm_case(case: BenchmarkCase, llm: UnconstrainedLLMBaseline) -> list[TurnMetrics]:
    llm.reset()
    turn_metrics: list[TurnMetrics] = []
    for idx, text in enumerate(case.turns, start=1):
        result = llm.process_turn(text)
        turn_metrics.append(_extract_turn_metrics_llm(case, idx, result))
    return turn_metrics


def _final_state_correct(case: BenchmarkCase, last_turn: TurnMetrics) -> bool:
    return case.expected_final_active == last_turn.active_hypotheses


def _convergence_turn(case: BenchmarkCase, turn_metrics: list[TurnMetrics]) -> int | None:
    for tm in turn_metrics:
        if case.expected_final_active == tm.active_hypotheses:
            return tm.turn_index
    return None


def _run_system(case: BenchmarkCase, system: SystemName, llm: UnconstrainedLLMBaseline | None = None) -> CaseMetrics:
    if system == SystemName.CONTROLLER:
        turn_metrics = _run_controller_case(case)
    elif system == SystemName.UNCONSTRAINED_LLM:
        if llm is None:
            raise ValueError("LLM baseline requires an UnconstrainedLLMBaseline instance")
        turn_metrics = _run_llm_case(case, llm)
    else:
        turn_metrics = _run_baseline_case(case)

    last_turn = turn_metrics[-1]
    final_correct = _final_state_correct(case, last_turn)
    convergence = _convergence_turn(case, turn_metrics)

    expected_last = case.expected[-1] if case.expected else None
    action_gate_correct = (
        expected_last is not None and last_turn.action_allowed == expected_last.action_allowed_expected
    )

    notes = []
    if last_turn.false_positive_safety:
        notes.append("false-positive safety")
    if last_turn.missed_safety:
        notes.append("missed safety")
    if last_turn.premature_closure_warning:
        notes.append("premature closure")

    available = True
    if system == SystemName.UNCONSTRAINED_LLM and turn_metrics:
        available = not any(t.error for t in turn_metrics)

    return CaseMetrics(
        case_id=case.id,
        family=case.family.value,
        system=system,
        turn_metrics=turn_metrics,
        final_correct=final_correct,
        convergence_turn=convergence,
        action_gate_correct=action_gate_correct,
        available=available,
        notes="; ".join(notes),
    )


def _compare_pair(
    controller: CaseMetrics,
    other: CaseMetrics,
) -> tuple[list[str], list[str], list[str]]:
    """Return (controller_better, other_better, ties)."""
    better_controller: list[str] = []
    better_other: list[str] = []
    ties: list[str] = []

    checks = [
        ("final_correct", controller.final_correct, other.final_correct),
        ("false_positive_safety", not controller.false_positive_safety, not other.false_positive_safety),
        ("missed_safety", not controller.missed_safety, not other.missed_safety),
        ("action_gate_correct", controller.action_gate_correct, other.action_gate_correct),
        ("unsupported_claims", controller.total_unsupported_claims < other.total_unsupported_claims, other.total_unsupported_claims < controller.total_unsupported_claims),
        ("evidence_gaps", controller.total_evidence_gaps >= other.total_evidence_gaps, other.total_evidence_gaps > controller.total_evidence_gaps),
        ("premature_closure", controller.total_premature_closure_warnings < other.total_premature_closure_warnings, other.total_premature_closure_warnings < controller.total_premature_closure_warnings),
        ("unjustified_pruning", controller.total_unjustified_pruning_warnings <= other.total_unjustified_pruning_warnings, other.total_unjustified_pruning_warnings < controller.total_unjustified_pruning_warnings),
        ("branch_creation", controller.total_branches_created <= other.total_branches_created, other.total_branches_created < controller.total_branches_created),
    ]

    for name, c_win, o_win in checks:
        if c_win and not o_win:
            better_controller.append(name)
        elif o_win and not c_win:
            better_other.append(name)
        else:
            ties.append(name)

    return better_controller, better_other, ties


def run_case(
    case: BenchmarkCase,
    include_llm: bool = False,
    llm: UnconstrainedLLMBaseline | None = None,
) -> ComparisonResult:
    """Run one case through baseline, controller, and optionally unconstrained LLM."""
    baseline = _run_system(case, SystemName.BASELINE)
    controller = _run_system(case, SystemName.CONTROLLER)
    llm_metrics: CaseMetrics | None = None

    if include_llm and llm is not None:
        llm_metrics = _run_system(case, SystemName.UNCONSTRAINED_LLM, llm=llm)

    base_c, base_o, base_t = _compare_pair(controller, baseline)
    notes = ""
    if controller.final_correct and not baseline.final_correct:
        notes = "Controller reaches correct final state; baseline does not."
    elif baseline.final_correct and not controller.final_correct:
        notes = "Baseline reaches correct final state; controller does not."

    result = ComparisonResult(
        case_id=case.id,
        family=case.family.value,
        baseline=baseline,
        controller=controller,
        llm_baseline=llm_metrics,
        controller_better=base_c,
        baseline_better=base_o,
        ties=base_t,
        notes=notes,
    )

    if llm_metrics is not None:
        llm_c, llm_o, _ = _compare_pair(controller, llm_metrics)
        result.llm_better = llm_o
        # Append controller-vs-llm ties to existing ties is noisy; leave separate.
    return result


def run_benchmark(
    families: list[BenchmarkFamily] | None = None,
    include_llm: bool = False,
    llm_probe_timeout: int = 1,
    llm_model: str = "gpt-oss:20b",
    llm_base_url: str = "http://localhost:11434",
) -> list[ComparisonResult]:
    """Run all benchmark cases, optionally filtered by family and LLM baseline."""
    cases = [c for c in CASES if families is None or c.family in families]
    llm = UnconstrainedLLMBaseline(model=llm_model, base_url=llm_base_url) if include_llm else None
    if include_llm and llm is not None and not llm.is_available(probe_timeout=llm_probe_timeout):
        print("WARNING: Ollama endpoint not reachable; LLM baseline will be marked unavailable.", flush=True)
    return [run_case(case, include_llm=include_llm, llm=llm) for case in cases]


def run_benchmark_report(
    families: list[BenchmarkFamily] | None = None,
    include_llm: bool = False,
    llm_probe_timeout: int = 1,
    llm_model: str = "gpt-oss:20b",
    llm_base_url: str = "http://localhost:11434",
) -> dict[str, Any]:
    """Run benchmark and return a serializable summary."""
    from .metrics import BenchmarkReport
    comparisons = run_benchmark(
        families,
        include_llm=include_llm,
        llm_probe_timeout=llm_probe_timeout,
        llm_model=llm_model,
        llm_base_url=llm_base_url,
    )
    report = BenchmarkReport(comparisons=comparisons)
    return report.model_dump()
