"""Risk/safety layer with priority interrupts."""

from enum import Enum

from pydantic import BaseModel, Field

from .provenance import ProvenanceRecord


class SafetyFlag(str, Enum):
    """Safety conditions that need priority handling."""

    SUICIDALITY = "SUICIDALITY"
    SELF_HARM = "SELF_HARM"
    HOMICIDALITY = "HOMICIDALITY"
    MANIA = "MANIA"
    PSYCHOSIS = "PSYCHOSIS"
    DELIRIUM = "DELIRIUM"
    INTOXICATION = "INTOXICATION"
    WITHDRAWAL = "WITHDRAWAL"
    SEVERE_MEDICATION_REACTION = "SEVERE_MEDICATION_REACTION"
    SELF_CARE_INABILITY = "SELF_CARE_INABILITY"
    OTHER_URGENT = "OTHER_URGENT"


class PriorityLevel(str, Enum):
    EMERGENT = "EMERGENT"      # stop normal reasoning, direct to emergency care
    URGENT = "URGENT"          # interrupt current branch, surface immediately
    ELEVATED = "ELEVATED"      # raise in output, require monitoring plan
    ROUTINE = "ROUTINE"


class SafetyInterrupt(BaseModel):
    """A safety finding that can interrupt normal diagnostic convergence."""

    flag: SafetyFlag
    level: PriorityLevel
    description: str
    required_action: str = ""
    overrides_branch_selection: bool = False
    provenance: ProvenanceRecord


class RiskFinding(BaseModel):
    """A documented risk/safety observation about a patient."""

    flag: SafetyFlag
    level: PriorityLevel
    description: str
    source_observation: str = ""  # what the patient/clinician reported
    assessment_instrument_scores: dict[str, float] = Field(default_factory=dict)
    provenance: ProvenanceRecord
    # Assertion context from the clinical NLP layer, e.g. PRESENT, ABSENT, FAMILY.
    assertion_status: str = "PRESENT"
    # False when the mention was negated, hypothetical, or about a relative.
    # The finding is still recorded; it simply must not escalate to an interrupt.
    counts_toward_interrupt: bool = True
    suppression_reason: str = ""


class SafetyCheck(BaseModel):
    """Result of a safety scan on user input or patient state.

    Separates three concepts:
      * signals: all detected risk markers (silent, continuous)
      * assessment_indicated: whether the clinical context supports a formal
        safety assessment protocol or recommendation
      * interrupt: an active safety finding that meets the configured
        emergency/urgent threshold and overrides ordinary reasoning
    """

    signals: list[RiskFinding] = Field(default_factory=list)
    assessment_indicated: bool = False
    assessment_protocols: list[str] = Field(default_factory=list)
    interrupt: SafetyInterrupt | None = None
    highest_priority: PriorityLevel | None = None

    @property
    def triggered(self) -> list[RiskFinding]:
        """Backward-compatible alias for all detected signals."""
        return self.signals

    @property
    def actionable(self) -> list[RiskFinding]:
        """Signals asserted about the patient that may escalate to an interrupt."""
        return [s for s in self.signals if s.counts_toward_interrupt]

    @property
    def suppressed(self) -> list[RiskFinding]:
        """Signals detected but withheld from escalation, retained for audit."""
        return [s for s in self.signals if not s.counts_toward_interrupt]

    def is_interrupt(self) -> bool:
        return self.interrupt is not None or self.highest_priority in (
            PriorityLevel.EMERGENT,
            PriorityLevel.URGENT,
        )

    def is_assessment_indicated(self) -> bool:
        return self.assessment_indicated or self.is_interrupt()
