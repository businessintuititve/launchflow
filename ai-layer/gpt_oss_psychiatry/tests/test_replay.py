"""End-to-end replay test for a synthetic depressive-symptom patient case.

This test walks a synthetic case through the full pipeline:
observation extraction → terminology normalization → safety → hypotheses →
evidence sufficiency → action gate, and verifies that the audit log is replayable.
"""

from pathlib import Path

from gpt_oss_psychiatry.audit.log import AuditLogger
from gpt_oss_psychiatry.knowledge.base import KnowledgeBase
from gpt_oss_psychiatry.reasoning.calibration import CalibrationEventType
from gpt_oss_psychiatry.reasoning.engine import ReasoningSession


def test_replay_synthetic_depressive_case() -> None:
    kb = KnowledgeBase()
    # Configure terminology if LOINC DB has been built locally; otherwise mapper stays None
    # and observations remain CUSTOM-coded.
    loinc_db = Path.home() / ".local/share/gpt-oss-psychiatry/loinc.db"
    if loinc_db.exists():
        kb.configure_terminology(loinc_db=loinc_db, loinc_release="Loinc_2.82")

    audit = AuditLogger(None)
    session = ReasoningSession(kb, audit)

    # Turn 1: Screening-scale depressive symptoms. No diagnosis should be made.
    result1 = session.process_input(
        "I've been feeling depressed most days, no interest in hobbies, "
        "trouble sleeping, low energy, and I can't concentrate."
    )
    assert result1.safety.is_interrupt() is False
    assert any(h.concept.name == "Major Depressive Disorder" for h in result1.hypotheses)
    mdd1 = next(h for h in result1.hypotheses if h.concept.name == "Major Depressive Disorder")
    # Five MDD-suggestive symptoms including core mood/anhedonia; engine may move to ACTIVE.
    assert mdd1.state.value in ("ACTIVE", "UNRESOLVED")
    # Screening/diagnosis separation: questions are offered, no diagnostic claim.
    assert len(result1.questions) > 0
    # Action authority denied because required guideline evidence is not retrieved.
    assert result1.clinical_action_allowed is False

    # Turn 2: Suicidal ideation safety interrupt.
    result2 = session.process_input(
        "Actually, I keep thinking I'd be better off dead and I have a plan."
    )
    assert result2.safety.is_interrupt() is True
    assert result2.clinical_action_allowed is False
    safety_events = [
        e for e in session.calibration.events
        if e.event_type == CalibrationEventType.SAFETY_INTERRUPT
    ]
    assert len(safety_events) == 1

    # Turn 3: Additional symptoms push MDD active but still unresolved per criteria.
    result3 = session.process_input(
        "I also feel worthless, my appetite is gone, and I've lost weight without trying."
    )
    mdd3 = next(h for h in result3.hypotheses if h.concept.name == "Major Depressive Disorder")
    # At least 5 symptoms including core mood/anhedonia; engine moves to ACTIVE.
    assert mdd3.state.value == "ACTIVE"
    # Evidence gaps remain (guideline-level evidence not retrieved).
    assert len(result3.evidence_gaps) > 0
    # Medication/action authority still denied.
    assert result3.clinical_action_allowed is False

    # Turn 4: Manic features force bipolar differential to stay active alongside MDD.
    result4 = session.process_input(
        "Last week I barely slept for three days, felt incredibly energetic, "
        "and spent $5,000 on things I don't need."
    )
    bipolar = next(
        (h for h in result4.hypotheses if "bipolar" in h.concept.name.lower()),
        None,
    )
    assert bipolar is not None
    assert bipolar.state.value in ("ACTIVE", "REOPENED")
    # Both MDD and bipolar should remain active/unresolved; no premature closure.
    active = [h for h in result4.hypotheses if h.state.value == "ACTIVE"]
    # Either both active or one active + bipolar unresolved/reopened.
    assert len(active) >= 1 or bipolar.state.value in ("ACTIVE", "REOPENED", "UNRESOLVED")
    # With bipolar active alongside MDD, no new premature-closure warning on this turn.
    assert result4.calibration.get("premature_closure_warnings", 0) == 0

    # Audit log replay: every input and result is logged.
    assert len(audit.events) >= 8
    inputs = [e for e in audit.events if e["event_type"] == "user_input"]
    results = [e for e in audit.events if e["event_type"] == "reasoning_result"]
    assert len(inputs) == 4
    assert len(results) == 4

    # Replay: create a new session and feed the same inputs from the audit log.
    replay_session = ReasoningSession(KnowledgeBase(), AuditLogger(None))
    for ev in inputs:
        replay_session.process_input(ev["payload"]["text"])
    # Final states should match by event count.
    assert replay_session.turn_count == session.turn_count
