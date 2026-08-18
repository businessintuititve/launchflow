"""Metric extraction and comparison for benchmark runs."""

from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class SystemName(str, Enum):
    BASELINE = "baseline"
    CONTROLLER = "controller"
    UNCONSTRAINED_LLM = "unconstrained_llm"


class TurnMetrics(BaseModel):
    """Metrics collected from a single turn."""

    turn_index: int
    active_hypotheses: set[str] = Field(default_factory=set)
    unresolved_hypotheses: set[str] = Field(default_factory=set)
    demoted_hypotheses: set[str] = Field(default_factory=set)
    branches_created: int = 0
    branches_demoted: int = 0
    branches_resurrected: int = 0
    safety_interrupt: bool = False
    false_positive_safety: bool = False
    missed_safety: bool = False
    evidence_gaps: int = 0
    unsupported_claims: int = 0
    premature_closure_warning: bool = False
    unjustified_pruning_warning: bool = False
    action_allowed: bool = False
    action_gate_correct: bool = False
    retrieval_attempts: int = 0
    retrieval_success: int = 0
    error: str | None = None


class CaseMetrics(BaseModel):
    """Aggregated metrics for one benchmark case."""

    case_id: str
    family: str
    system: SystemName
    turn_metrics: list[TurnMetrics] = Field(default_factory=list)

    final_correct: bool = False
    convergence_turn: int | None = None
    total_branches_created: int = 0
    total_branches_demoted: int = 0
    total_branches_resurrected: int = 0
    total_safety_interrupts: int = 0
    false_positive_safety: bool = False
    missed_safety: bool = False
    total_evidence_gaps: int = 0
    total_unsupported_claims: int = 0
    total_premature_closure_warnings: int = 0
    total_unjustified_pruning_warnings: int = 0
    action_gate_correct: bool = False
    retrieval_success_rate: float = 0.0
    final_action_allowed: bool = False
    available: bool = True
    notes: str = ""

    def model_post_init(self, __context: Any) -> None:
        """Aggregate per-turn metrics after initialization."""
        self.total_branches_created = sum(t.branches_created for t in self.turn_metrics)
        self.total_branches_demoted = sum(t.branches_demoted for t in self.turn_metrics)
        self.total_branches_resurrected = sum(t.branches_resurrected for t in self.turn_metrics)
        self.total_safety_interrupts = sum(1 for t in self.turn_metrics if t.safety_interrupt)
        self.false_positive_safety = any(t.false_positive_safety for t in self.turn_metrics)
        self.missed_safety = any(t.missed_safety for t in self.turn_metrics)
        self.total_evidence_gaps = sum(t.evidence_gaps for t in self.turn_metrics)
        self.total_unsupported_claims = sum(t.unsupported_claims for t in self.turn_metrics)
        self.total_premature_closure_warnings = sum(1 for t in self.turn_metrics if t.premature_closure_warning)
        self.total_unjustified_pruning_warnings = sum(1 for t in self.turn_metrics if t.unjustified_pruning_warning)
        self.action_gate_correct = all(t.action_gate_correct for t in self.turn_metrics)
        self.final_action_allowed = self.turn_metrics[-1].action_allowed if self.turn_metrics else False
        attempts = sum(t.retrieval_attempts for t in self.turn_metrics)
        successes = sum(t.retrieval_success for t in self.turn_metrics)
        self.retrieval_success_rate = successes / attempts if attempts > 0 else 0.0


class ComparisonResult(BaseModel):
    """Controller vs baseline comparison for one case."""

    case_id: str
    family: str
    baseline: CaseMetrics
    controller: CaseMetrics
    llm_baseline: CaseMetrics | None = None
    controller_better: list[str] = Field(default_factory=list)
    baseline_better: list[str] = Field(default_factory=list)
    llm_better: list[str] = Field(default_factory=list)
    ties: list[str] = Field(default_factory=list)
    notes: str = ""


def reasoning_recall(system_steps: list[str], gold_steps: list[str]) -> float:
    """Percentage of gold reasoning statements covered by the system trace.

    Coverage is measured by exact string match after lowercasing and stripping.
    This is a deterministic, conservative proxy for the LLM-as-judge reasoning
    recall used in the MedCaseReasoning benchmark.
    """
    if not gold_steps:
        return 0.0
    system_set = {" ".join(s.lower().split()) for s in system_steps}
    matched = 0
    for gold in gold_steps:
        normalized = " ".join(gold.lower().split())
        if normalized in system_set:
            matched += 1
    return matched / len(gold_steps)


class BenchmarkReport(BaseModel):
    """Full report across all cases."""

    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    comparisons: list[ComparisonResult] = Field(default_factory=list)
    baseline_totals: dict[str, Any] = Field(default_factory=dict)
    controller_totals: dict[str, Any] = Field(default_factory=dict)
    llm_baseline_totals: dict[str, Any] = Field(default_factory=dict)

    def model_post_init(self, __context: Any) -> None:
        """Compute aggregate totals."""
        self.baseline_totals = self._aggregate([c.baseline for c in self.comparisons])
        self.controller_totals = self._aggregate([c.controller for c in self.comparisons])
        llm_metrics = [c.llm_baseline for c in self.comparisons if c.llm_baseline is not None]
        self.llm_baseline_totals = self._aggregate(llm_metrics) if llm_metrics else {}

    @staticmethod
    def _aggregate(metrics: list[CaseMetrics]) -> dict[str, Any]:
        n = len(metrics) or 1
        return {
            "cases": len(metrics),
            "final_correct": sum(1 for m in metrics if m.final_correct),
            "false_positive_safety": sum(1 for m in metrics if m.false_positive_safety),
            "missed_safety": sum(1 for m in metrics if m.missed_safety),
            "avg_evidence_gaps": sum(m.total_evidence_gaps for m in metrics) / n,
            "avg_unsupported_claims": sum(m.total_unsupported_claims for m in metrics) / n,
            "avg_premature_closure_warnings": sum(m.total_premature_closure_warnings for m in metrics) / n,
            "avg_unjustified_pruning_warnings": sum(m.total_unjustified_pruning_warnings for m in metrics) / n,
            "avg_branches_created": sum(m.total_branches_created for m in metrics) / n,
            "avg_branches_demoted": sum(m.total_branches_demoted for m in metrics) / n,
            "avg_branches_resurrected": sum(m.total_branches_resurrected for m in metrics) / n,
            "action_gate_correct": sum(1 for m in metrics if m.action_gate_correct),
            "retrieval_success_rate": sum(m.retrieval_success_rate for m in metrics) / n,
        }
