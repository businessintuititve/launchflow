"""Structured diagnostic reasoning trace.

A reasoning trace is a numbered, auditable chain of clinical inferences. It is
inspired by the MedCaseReasoning benchmark format, where each reasoning step is
a concise statement grounded by an explicit evidence span.
"""

from datetime import UTC, datetime
from enum import Enum

from pydantic import BaseModel, Field

from .provenance import ProvenanceRecord
from .terminology import ConceptReference


class ReasoningStepType(str, Enum):
    """Kind of reasoning step."""

    OBSERVATION = "OBSERVATION"
    HYPOTHESIS_ACTIVATION = "HYPOTHESIS_ACTIVATION"
    HYPOTHESIS_DEMOTION = "HYPOTHESIS_DEMOTION"
    EVIDENCE_RETRIEVAL = "EVIDENCE_RETRIEVAL"
    EVIDENCE_GAP = "EVIDENCE_GAP"
    DIFFERENTIAL_BRANCH = "DIFFERENTIAL_BRANCH"
    QUESTION_SELECTION = "QUESTION_SELECTION"
    SAFETY_INTERRUPT = "SAFETY_INTERRUPT"
    CONTRAINDICATION = "CONTRAINDICATION"
    INFERENCE = "INFERENCE"


class ReasoningStep(BaseModel):
    """One numbered inference in a diagnostic reasoning trace."""

    step_number: int
    step_type: ReasoningStepType
    claim: str
    evidence_span: str = ""
    source_text: str = ""
    concept: ConceptReference | None = None
    provenance: ProvenanceRecord | None = None
    confidence: str = "unknown"


class ReasoningTrace(BaseModel):
    """A complete, source-grounded reasoning trace for a clinical encounter."""

    trace_id: str
    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    case_presentation: str = ""
    steps: list[ReasoningStep] = Field(default_factory=list)
    final_diagnosis: str = ""
    evidence_gaps: list[str] = Field(default_factory=list)
    safety_notes: list[str] = Field(default_factory=list)

    def add_step(
        self,
        step_type: ReasoningStepType,
        claim: str,
        evidence_span: str = "",
        source_text: str = "",
        concept: ConceptReference | None = None,
        provenance: ProvenanceRecord | None = None,
        confidence: str = "unknown",
    ) -> ReasoningStep:
        step = ReasoningStep(
            step_number=len(self.steps) + 1,
            step_type=step_type,
            claim=claim,
            evidence_span=evidence_span,
            source_text=source_text,
            concept=concept,
            provenance=provenance,
            confidence=confidence,
        )
        self.steps.append(step)
        return step

    def to_text(self) -> str:
        """Render the trace as a numbered, MedCaseReasoning-style text."""
        lines = []
        if self.case_presentation:
            lines.append(f"Case presentation: {self.case_presentation}")
        for step in self.steps:
            evidence = f" [{step.evidence_span}]" if step.evidence_span else ""
            lines.append(f"{step.step_number}. {step.claim}{evidence}")
        if self.evidence_gaps:
            lines.append("Evidence gaps: " + ", ".join(self.evidence_gaps))
        if self.safety_notes:
            lines.append("Safety notes: " + ", ".join(self.safety_notes))
        return "\n".join(lines)
