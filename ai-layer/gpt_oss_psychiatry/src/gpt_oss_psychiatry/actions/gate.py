"""Clinical action gate.

Diagnosis/reasoning and action authority have separate thresholds. A system may
have enough evidence to say "consistent with X" while still lacking enough to
recommend changing medication.
"""

from ..models.hypothesis import EvidenceSufficiencyGate, Hypothesis
from ..models.safety import SafetyCheck


class ActionGate:
    """Determines whether evidence is sufficient for a specific clinical action."""

    def __init__(self, require_human_review: bool = True) -> None:
        self.require_human_review = require_human_review

    def allow_action(
        self,
        action: str,
        hypotheses: list[Hypothesis],
        safety: SafetyCheck,
        evidence_gaps: list[EvidenceSufficiencyGate],
        required_states: set[str] | None = None,
    ) -> tuple[bool, str]:
        """Return (allowed, reason)."""
        if safety.is_interrupt():
            return False, f"Action '{action}' blocked: active safety interrupt."
        if evidence_gaps:
            return False, f"Action '{action}' blocked: unresolved evidence gaps."
        states = {h.state for h in hypotheses}
        req = required_states or {"ACTIVE"}
        if not (states & req):
            return False, f"Action '{action}' blocked: no hypothesis in required state {req}."
        if self.require_human_review:
            return False, f"Action '{action}' requires qualified human review; system can summarize only."
        return True, f"Action '{action}' passes automated gate (human review still required in production)."
