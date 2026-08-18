#!/usr/bin/env python3
from pathlib import Path
import sys

ROOT = Path.home() / "Desktop" / "gpt_oss_psychiatry"
INTENT = ROOT / "src/gpt_oss_psychiatry/models/intent.py"
ENGINE = ROOT / "src/gpt_oss_psychiatry/reasoning/engine.py"
QUESTIONS = ROOT / "src/gpt_oss_psychiatry/reasoning/questions.py"
TEST = ROOT / "tests/test_clinician_cds_mode.py"

for p in (INTENT, ENGINE, QUESTIONS):
    if not p.exists():
        sys.exit(f"Missing expected file: {p}")

def backup(path, suffix):
    b = Path(str(path) + suffix)
    b.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    print(f"Backup: {b}")

# 1) intent.py
intent = INTENT.read_text(encoding="utf-8")
backup(INTENT, ".bak_clinician_cds")
intent = intent.replace(
'''    def is_clinical_encounter(self) -> bool:
        """Clinical state mutation and assessment are permitted only for these intents."""
        return self.intent in (IntentMode.CLINICAL_CASE, IntentMode.PERSONAL_CLINICAL)
''',
'''    def is_clinical_encounter(self) -> bool:
        """Clinician-CDS mode: only explicit clinical cases may mutate clinical state.

        PERSONAL_CLINICAL remains in the enum for compatibility but is disabled
        as an operating mode in this build.
        """
        return self.intent == IntentMode.CLINICAL_CASE
''',
1,
)
INTENT.write_text(intent, encoding="utf-8")
print(f"Patched: {INTENT}")

# 2) engine.py
engine = ENGINE.read_text(encoding="utf-8")
backup(ENGINE, ".bak_clinician_cds")

engine = engine.replace(
    "    mode: InterviewMode = InterviewMode.PATIENT_INTERVIEW\n",
    "    mode: InterviewMode = InterviewMode.CLINICIAN_CDS\n",
    1,
)

# Add explicit clinician mode to ReasoningResult constructors if not present.
engine = engine.replace(
'''            result = ReasoningResult(
                turn_id=turn_id,
''',
'''            result = ReasoningResult(
                turn_id=turn_id,
                mode=InterviewMode.CLINICIAN_CDS,
''',
1,
)
engine = engine.replace(
'''        result = ReasoningResult(
            turn_id=turn_id,
''',
'''        result = ReasoningResult(
            turn_id=turn_id,
            mode=InterviewMode.CLINICIAN_CDS,
''',
1,
)

old_qblock = '''        questions = select_questions(
            self.disorders,
            self.patient,
            limit=3,
            safety_assessment_indicated=safety.is_assessment_indicated(),
        )
'''
new_qblock = '''        questions = select_questions(
            self.disorders,
            self.patient,
            limit=3,
            safety_assessment_indicated=safety.is_assessment_indicated(),
        )

        # Clinician-facing CDS: expose missing information as data requests.
        data_requests = [f"Obtain/clarify: {q.text}" for q in questions]
'''
if old_qblock in engine:
    engine = engine.replace(old_qblock, new_qblock, 1)

engine = engine.replace(
'''            questions=questions,
            clinical_action_allowed=clinical_action_allowed,
''',
'''            questions=questions,
            data_requests=data_requests,
            clinical_action_allowed=clinical_action_allowed,
''',
1,
)

ENGINE.write_text(engine, encoding="utf-8")
print(f"Patched: {ENGINE}")

# 3) questions.py
questions = QUESTIONS.read_text(encoding="utf-8")
backup(QUESTIONS, ".bak_clinician_cds")

questions = questions.replace(
    "(Bipolar screen) Have you ever had a period of unusually elevated, expansive, or irritable mood lasting ",
    "Establish whether there has ever been a period of unusually elevated, expansive, or irritable mood lasting ",
)
questions = questions.replace(
    "Do you use alcohol, cannabis, stimulants, or other substances, and did your mood symptoms ",
    "Establish alcohol, cannabis, stimulant, and other substance exposure, and whether mood symptoms ",
)
questions = questions.replace(
    "Have you had recent thyroid, anemia, or sleep-apnea evaluation, and are symptoms such ",
    "Establish whether recent thyroid, anemia, or sleep-apnea evaluation has been performed, and whether symptoms such ",
)
questions = questions.replace(
    "Are you having thoughts of hurting yourself or that you would be better off dead? If yes, do you have a plan or intent?",
    "Establish current suicidal ideation, including plan or intent if ideation is present.",
)
questions = questions.replace(
    'text=f"Can you clarify: {feature.feature}?",',
    'text=f"Clarify/obtain: {feature.feature}.",',
)

QUESTIONS.write_text(questions, encoding="utf-8")
print(f"Patched: {QUESTIONS}")

# 4) regression tests
test_code = '''from gpt_oss_psychiatry.audit.log import AuditLogger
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
'''
TEST.write_text(test_code, encoding="utf-8")
print(f"Created: {TEST}")

print()
print("Patch complete.")
print("Run:")
print(f"  cd {ROOT}")
print("  source .venv/bin/activate")
print("  pytest -q")
print("  ruff check src tests --fix")
print("  mypy src")
