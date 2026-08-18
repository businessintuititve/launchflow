#!/usr/bin/env python3
from pathlib import Path
import sys

ROOT = Path.home() / "Desktop" / "gpt_oss_psychiatry"
ENGINE = ROOT / "src/gpt_oss_psychiatry/reasoning/engine.py"
QUESTIONS = ROOT / "src/gpt_oss_psychiatry/reasoning/questions.py"

for p in (ENGINE, QUESTIONS):
    if not p.exists():
        sys.exit(f"Missing expected file: {p}")

def backup(path, suffix):
    b = Path(str(path) + suffix)
    b.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    print(f"Backup: {b}")

engine = ENGINE.read_text(encoding="utf-8")
backup(ENGINE, ".bak_meta_safety_questions")

old_eval = '''    def _evaluate_domain_activation(
        self,
        text: str,
        safety: SafetyCheck,
        turn_id: str,
    ) -> DomainActivationStatus:
        """Domain/encounter activation gate: the entry point to all clinical reasoning."""
        if self.psychiatric_domain_active:
            return DomainActivationStatus(
                domain_active=True,
                psychiatric_encounter_active=True,
                reason="Psychiatric domain already active.",
            )
        if safety.triggered:
            return self._activate_domain(
                text,
                turn_id,
                reason=f"Safety signal triggered: {', '.join(f.flag.value for f in safety.triggered)}",
                licensing_event=LicensingEvent.DOMAIN_ACTIVATION,
            )
        if self._domain_activation_triggered(text, safety):
            return self._activate_domain(
                text,
                turn_id,
                reason="User requested psychiatric/medical assessment or input contained clinical evidence.",
                licensing_event=LicensingEvent.DOMAIN_ACTIVATION,
            )
        return DomainActivationStatus(
            domain_active=False,
            psychiatric_encounter_active=False,
            reason="No psychiatric intent or clinical evidence detected; generic conversation.",
        )
'''

new_eval = '''    def _evaluate_domain_activation(
        self,
        text: str,
        safety: SafetyCheck,
        turn_id: str,
    ) -> DomainActivationStatus:
        """Separate psychiatry topic/meta questions from true clinical encounters."""
        text_l = text.lower().strip()

        meta_phrases = (
            "what capacity do you have",
            "what can you do",
            "what are your capabilities",
            "your capabilities",
            "are you a clinical tool",
            "you should be a clinical tool",
            "how do you work",
            "what do you know about psychiatry",
        )
        if any(phrase in text_l for phrase in meta_phrases):
            return DomainActivationStatus(
                domain_active=True,
                psychiatric_encounter_active=False,
                reason="Meta/system psychiatry question; knowledge domain available without clinical encounter.",
            )

        if self.psychiatric_domain_active:
            return DomainActivationStatus(
                domain_active=True,
                psychiatric_encounter_active=True,
                reason="Psychiatric clinical encounter already active.",
            )

        if safety.triggered:
            return self._activate_domain(
                text,
                turn_id,
                reason=f"Safety signal triggered: {', '.join(f.flag.value for f in safety.triggered)}",
                licensing_event=LicensingEvent.DOMAIN_ACTIVATION,
            )

        if self._domain_activation_triggered(text, safety):
            return self._activate_domain(
                text,
                turn_id,
                reason="User requested psychiatric/medical assessment or input contained clinical evidence.",
                licensing_event=LicensingEvent.DOMAIN_ACTIVATION,
            )

        return DomainActivationStatus(
            domain_active=False,
            psychiatric_encounter_active=False,
            reason="No psychiatric intent or clinical evidence detected; generic conversation.",
        )
'''

if old_eval not in engine:
    sys.exit("Could not find exact _evaluate_domain_activation() block.")
engine = engine.replace(old_eval, new_eval, 1)

old_call = '        questions = select_questions(self.disorders, self.patient, limit=3)\n'
new_call = '''        questions = select_questions(
            self.disorders,
            self.patient,
            limit=3,
            safety_assessment_indicated=safety.is_assessment_indicated(),
        )
'''
if old_call not in engine:
    sys.exit("Could not find select_questions() call.")
engine = engine.replace(old_call, new_call, 1)
ENGINE.write_text(engine, encoding="utf-8")
print(f"Patched: {ENGINE}")

questions = QUESTIONS.read_text(encoding="utf-8")
backup(QUESTIONS, ".bak_conditional_suicide")

old_sig = 'def select_questions(disorders: list[DisorderRecord], patient: PatientState, limit: int = 3) -> list[Question]:\n'
new_sig = '''def select_questions(
    disorders: list[DisorderRecord],
    patient: PatientState,
    limit: int = 3,
    safety_assessment_indicated: bool = False,
) -> list[Question]:
'''
if old_sig not in questions:
    sys.exit("Could not find select_questions() signature.")
questions = questions.replace(old_sig, new_sig, 1)

old_loop = '''    # Universal default questions (safety, substance, medical mimics, mood history).
    for q in DEFAULT_MDD_QUESTIONS:
        if any(qc.urn in answered_concepts for qc in q.target_concepts):
            continue
        questions.append(q)
'''

new_loop = '''    # Default discriminating questions. Suicide/self-harm assessment is not
    # universal; surface it only when the safety layer says assessment is indicated.
    for q in DEFAULT_MDD_QUESTIONS:
        if q.question_id == "q-suicide" and not safety_assessment_indicated:
            continue
        if any(qc.urn in answered_concepts for qc in q.target_concepts):
            continue
        questions.append(q)
'''

if old_loop not in questions:
    sys.exit("Could not find DEFAULT_MDD_QUESTIONS loop.")
questions = questions.replace(old_loop, new_loop, 1)
QUESTIONS.write_text(questions, encoding="utf-8")
print(f"Patched: {QUESTIONS}")

print()
print("Now run:")
print(f"  cd {ROOT}")
print("  source .venv/bin/activate")
print("  pytest -q")
print("  ruff check src tests --fix")
print("  mypy src")
