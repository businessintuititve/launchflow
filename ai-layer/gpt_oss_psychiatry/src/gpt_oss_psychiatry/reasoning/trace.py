"""Build a structured reasoning trace from a reasoning result.

The trace mirrors the clinician-authored, numbered reasoning statements used in the
MedCaseReasoning benchmark, making it possible to evaluate the system on reasoning
recall in addition to final-diagnosis accuracy.
"""

from ..models.reasoning_trace import ReasoningStepType, ReasoningTrace
from .engine import ReasoningResult


def build_reasoning_trace(result: ReasoningResult, case_presentation: str = "") -> ReasoningTrace:
    """Convert a ReasoningResult into a numbered, source-grounded reasoning trace."""
    trace = ReasoningTrace(
        trace_id=result.turn_id,
        case_presentation=case_presentation,
    )

    if result.safety.is_interrupt():
        for finding in result.safety.triggered:
            trace.add_step(
                step_type=ReasoningStepType.SAFETY_INTERRUPT,
                claim=f"Safety interrupt: {finding.flag.value} ({finding.level.value}).",
                evidence_span=finding.description,
                source_text=finding.source_observation,
                provenance=finding.provenance,
                confidence="established",
            )

    for obs in result.hypotheses:
        if obs.state.value in {"ACTIVE", "REOPENED"}:
            trace.add_step(
                step_type=ReasoningStepType.HYPOTHESIS_ACTIVATION,
                claim=f"{obs.concept.display or obs.concept.name} is an active hypothesis.",
                concept=obs.concept,
                confidence=f"{obs.confidence:.2f}",
            )
        elif obs.state.value == "DEMOTED":
            trace.add_step(
                step_type=ReasoningStepType.HYPOTHESIS_DEMOTION,
                claim=f"{obs.concept.display or obs.concept.name} has been demoted.",
                concept=obs.concept,
            )
        elif obs.state.value == "REJECTED":
            trace.add_step(
                step_type=ReasoningStepType.HYPOTHESIS_DEMOTION,
                claim=f"{obs.concept.display or obs.concept.name} has been rejected.",
                concept=obs.concept,
            )

    for gap in result.evidence_gaps:
        trace.add_step(
            step_type=ReasoningStepType.EVIDENCE_GAP,
            claim=f"Insufficient evidence for: {gap.claim}",
            provenance=gap.retrieved_sources[0] if gap.retrieved_sources else None,
        )

    for question in result.questions:
        trace.add_step(
            step_type=ReasoningStepType.QUESTION_SELECTION,
            claim=f"High-value question: {question.text}",
            concept=question.target_concepts[0] if question.target_concepts else None,
            evidence_span=question.rationale,
        )

    return trace
