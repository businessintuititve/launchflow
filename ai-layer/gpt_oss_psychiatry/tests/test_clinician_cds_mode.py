from gpt_oss_psychiatry.audit.log import AuditLogger
from gpt_oss_psychiatry.knowledge.base import KnowledgeBase
from gpt_oss_psychiatry.reasoning.engine import InterviewMode, ReasoningSession

LITHIUM_CASE = (
    "A 67-year-old woman with atrial fibrillation, CKD stage 3, type 2 diabetes, "
    "and hypothyroidism presents with new fatigue, confusion, tremor, nausea, and gait "
    "instability. Her medications are lithium, sertraline, lisinopril, hydrochlorothiazide, "
    "metformin, levothyroxine, and apixaban. She recently developed gastroenteritis with poor "
    "oral intake. Identify the leading diagnosis, important differential diagnoses, medication "
    "interactions contributing to the presentation, laboratory tests you would obtain, and which "
    "medications require immediate review. Explain your reasoning."
)

def test_reasoning_result_defaults_to_clinician_cds() -> None:
    session = ReasoningSession(KnowledgeBase(), AuditLogger(None))
    result = session.process_input(LITHIUM_CASE)
    assert result.mode == InterviewMode.CLINICIAN_CDS

def test_no_routine_suicide_question_without_safety_signal() -> None:
    session = ReasoningSession(KnowledgeBase(), AuditLogger(None))
    result = session.process_input(LITHIUM_CASE)
    assert not any(
        "suicid" in q.text.lower() or "better off dead" in q.text.lower()
        for q in result.questions
    )
