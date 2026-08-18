"""Calibration instrumentation for the reasoning engine.

Tracks branch counts, creation/resurrection/pruning rates, evidence retrieval
success, confidence-vs-correctness proxies, and premature-closure signals so
the system can be audited and improved over time.
"""

from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class CalibrationEventType(str, Enum):
    DOMAIN_ACTIVATED = "DOMAIN_ACTIVATED"
    BRANCH_CREATED = "BRANCH_CREATED"
    BRANCH_RESURRECTED = "BRANCH_RESURRECTED"
    BRANCH_DEMOTED = "BRANCH_DEMOTED"
    BRANCH_REJECTED = "BRANCH_REJECTED"
    EVIDENCE_RETRIEVED = "EVIDENCE_RETRIEVED"
    EVIDENCE_GAP = "EVIDENCE_GAP"
    SAFETY_INTERRUPT = "SAFETY_INTERRUPT"
    PREMATURE_CLOSURE_WARNING = "PREMATURE_CLOSURE_WARNING"
    UNJUSTIFIED_PRUNING_WARNING = "UNJUSTIFIED_PRUNING_WARNING"


class CalibrationEvent(BaseModel):
    """One auditable calibration event."""

    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    turn_id: str = ""
    event_type: CalibrationEventType
    hypothesis_id: str = ""
    reason: str = ""
    detail: dict[str, Any] = Field(default_factory=dict)


class CalibrationLog(BaseModel):
    """Per-session calibration log."""

    events: list[CalibrationEvent] = Field(default_factory=list)

    def record(
        self,
        event_type: CalibrationEventType,
        turn_id: str,
        hypothesis_id: str = "",
        reason: str = "",
        detail: dict[str, Any] | None = None,
    ) -> None:
        self.events.append(
            CalibrationEvent(
                turn_id=turn_id,
                event_type=event_type,
                hypothesis_id=hypothesis_id,
                reason=reason,
                detail=detail or {},
            )
        )

    def snapshot(self, turn_id: str, hypotheses: list[Any], evidence_gaps: list[Any]) -> dict[str, Any]:
        """Return a JSON-serializable calibration snapshot for a turn."""
        turn_events = [e for e in self.events if e.turn_id == turn_id]
        created = [e for e in turn_events if e.event_type == CalibrationEventType.BRANCH_CREATED]
        resurrected = [e for e in turn_events if e.event_type == CalibrationEventType.BRANCH_RESURRECTED]
        demoted = [e for e in turn_events if e.event_type == CalibrationEventType.BRANCH_DEMOTED]
        rejected = [e for e in turn_events if e.event_type == CalibrationEventType.BRANCH_REJECTED]
        retrieved = [e for e in turn_events if e.event_type == CalibrationEventType.EVIDENCE_RETRIEVED]
        gaps = [e for e in turn_events if e.event_type == CalibrationEventType.EVIDENCE_GAP]
        premature = [e for e in turn_events if e.event_type == CalibrationEventType.PREMATURE_CLOSURE_WARNING]
        unjustified = [e for e in turn_events if e.event_type == CalibrationEventType.UNJUSTIFIED_PRUNING_WARNING]

        return {
            "turn_id": turn_id,
            "timestamp": datetime.now(UTC).isoformat(),
            "total_hypotheses": len(hypotheses),
            "active_hypotheses": sum(1 for h in hypotheses if h.state.value == "ACTIVE"),
            "unresolved_hypotheses": sum(1 for h in hypotheses if h.state.value == "UNRESOLVED"),
            "branches_created": len(created),
            "branches_resurrected": len(resurrected),
            "branches_demoted": len(demoted),
            "branches_rejected": len(rejected),
            "evidence_retrieval_attempts": len(retrieved) + len(gaps),
            "evidence_retrieval_success": len(retrieved),
            "evidence_gaps": len(evidence_gaps),
            "premature_closure_warnings": len(premature),
            "unjustified_pruning_warnings": len(unjustified),
            "events": [e.model_dump() for e in turn_events],
        }

    def detect_premature_closure(
        self,
        turn_id: str,
        active: list[Any],
        unresolved: list[Any],
        safety_interrupt: bool,
    ) -> str | None:
        """Return a warning if the engine appears to be closing prematurely."""
        if safety_interrupt:
            return None
        if len(active) == 1 and unresolved:
            # A single active hypothesis with unresolved competitors is suspicious
            # unless there is strong discriminating evidence.
            return (
                f"Premature closure risk: {active[0].concept.name} is the only active "
                f"hypothesis while {len(unresolved)} others remain unresolved."
            )
        return None

    def detect_unjustified_pruning(
        self,
        turn_id: str,
        newly_demoted_or_rejected: list[Any],
    ) -> str | None:
        """Return a warning if branches were pruned without documented evidence."""
        if not newly_demoted_or_rejected:
            return None
        # Every demotion/rejection should have at least one transition event with evidence.
        weak = [
            h for h in newly_demoted_or_rejected
            if not any(t.evidence for t in h.transitions if t.to_state.value in ("DEMOTED", "REJECTED"))
        ]
        if weak:
            names = ", ".join(h.concept.name for h in weak)
            return f"Unjustified pruning risk: {names} were demoted/rejected without transition evidence."
        return None
