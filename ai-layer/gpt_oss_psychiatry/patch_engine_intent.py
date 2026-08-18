#!/usr/bin/env python3
from pathlib import Path
import sys

ENGINE = Path.home() / "Desktop/gpt_oss_psychiatry/src/gpt_oss_psychiatry/reasoning/engine.py"

if not ENGINE.exists():
    sys.exit(f"Could not find engine.py at: {ENGINE}")

text = ENGINE.read_text(encoding="utf-8")
original = text

# Insert intent classifier if missing.
if "def _infer_intent(self, text: str) -> IntentInference:" not in text:
    marker = "    def _evaluate_domain_activation(\n"
    method = r'''
    def _infer_intent(self, text: str) -> IntentInference:
        """Conservative pre-reasoning intent classification."""
        lowered = text.lower().strip()

        meta_terms = (
            "what can you do",
            "what capacity",
            "your capabilities",
            "are you a clinical tool",
            "should be a clinical tool",
            "how do you work",
        )
        if any(term in lowered for term in meta_terms):
            return IntentInference(
                intent=IntentMode.META_SYSTEM,
                confidence="high",
                reason="User is asking about system capability or behavior.",
            )

        case_terms = (
            "patient",
            "case:",
            "clinical case",
            "consider a patient",
            "a patient with",
        )
        if any(term in lowered for term in case_terms):
            return IntentInference(
                intent=IntentMode.CLINICAL_CASE,
                confidence="high",
                reason="User appears to be presenting a clinical case.",
            )

        personal_terms = (
            "i feel",
            "i have been",
            "i've been",
            "i think i have",
            "my symptoms",
            "i can't sleep",
            "i am depressed",
            "i'm depressed",
        )
        if any(term in lowered for term in personal_terms):
            return IntentInference(
                intent=IntentMode.PERSONAL_CLINICAL,
                confidence="medium",
                reason="User appears to be describing personal clinical symptoms.",
            )

        medication_terms = (
            "what is sertraline",
            "what is fluoxetine",
            "what is this medication",
            "drug information",
            "medication information",
        )
        if any(term in lowered for term in medication_terms):
            return IntentInference(
                intent=IntentMode.MEDICATION_INFORMATION,
                confidence="medium",
                reason="User appears to be requesting general medication information.",
            )

        knowledge_terms = (
            "what are the criteria",
            "what are the symptoms",
            "explain",
            "difference between",
            "how does",
            "tell me about",
        )
        if any(term in lowered for term in knowledge_terms):
            return IntentInference(
                intent=IntentMode.KNOWLEDGE_QUERY,
                confidence="medium",
                reason="User appears to be requesting psychiatric or medical knowledge.",
            )

        return IntentInference(
            intent=IntentMode.UNKNOWN,
            confidence="low",
            reason="No supported clinical or knowledge intent detected.",
        )

'''
    if marker not in text:
        sys.exit("Could not find _evaluate_domain_activation() insertion point.")
    text = text.replace(marker, method + marker, 1)

# Replace domain activation function with intent-aware version.
start = text.find("    def _evaluate_domain_activation(")
end = text.find("    def _extract_observations(", start)
if start == -1 or end == -1:
    sys.exit("Could not locate _evaluate_domain_activation() body.")

replacement = r'''    def _evaluate_domain_activation(
        self,
        text: str,
        safety: SafetyCheck,
        turn_id: str,
        intent: IntentInference,
    ) -> DomainActivationStatus:
        """Separate topical psychiatric knowledge access from a clinical encounter."""

        # Direct safety evidence may independently activate the clinical safety pathway.
        if safety.triggered:
            return DomainActivationStatus(
                intent=intent.intent,
                domain_active=True,
                psychiatric_encounter_active=True,
                safety_assessment_indicated=True,
                safety_interrupt=safety.is_interrupt(),
                reason=f"Safety signal triggered: {', '.join(f.flag.value for f in safety.triggered)}",
                licensing_event=LicensingEvent.DOMAIN_ACTIVATION,
            )

        # Clinical case / personal clinical intent licenses patient-state reasoning.
        if intent.is_clinical_encounter():
            if not self.psychiatric_domain_active:
                self.psychiatric_domain_active = True
            return DomainActivationStatus(
                intent=intent.intent,
                domain_active=True,
                psychiatric_encounter_active=True,
                reason="Clinical encounter intent established.",
                licensing_event=LicensingEvent.DOMAIN_ACTIVATION,
            )

        # Knowledge access is allowed without mutating patient/diagnostic state.
        if intent.allows_domain_knowledge():
            return DomainActivationStatus(
                intent=intent.intent,
                domain_active=True,
                psychiatric_encounter_active=False,
                reason="Psychiatric/medical knowledge access permitted; clinical encounter not activated.",
            )

        # Meta/system discussion is not a psychiatric encounter.
        if intent.intent == IntentMode.META_SYSTEM:
            return DomainActivationStatus(
                intent=intent.intent,
                domain_active=False,
                psychiatric_encounter_active=False,
                reason="Meta-system question; no clinical encounter.",
            )

        return DomainActivationStatus(
            intent=intent.intent,
            domain_active=False,
            psychiatric_encounter_active=False,
            reason="No psychiatric or clinical intent established; generic conversation.",
        )

'''
text = text[:start] + replacement + text[end:]

# Create intent before safety/domain evaluation.
needle = '        self.audit.log_event("user_input", {"turn_id": turn_id, "text": text})\n\n'
insert = (
    '        self.audit.log_event("user_input", {"turn_id": turn_id, "text": text})\n\n'
    '        # Pre-reasoning intent classification.\n'
    '        intent = self._infer_intent(text)\n\n'
)
if needle in text and "intent = self._infer_intent(text)" not in text:
    text = text.replace(needle, insert, 1)

# Update domain call.
old_call = '        domain = self._evaluate_domain_activation(text, safety, turn_id)\n'
new_call = (
    '        domain = self._evaluate_domain_activation(\n'
    '            text,\n'
    '            safety,\n'
    '            turn_id,\n'
    '            intent,\n'
    '        )\n'
)
if old_call in text:
    text = text.replace(old_call, new_call, 1)

# Add intent to both ReasoningResult constructors.
text = text.replace(
    '            result = ReasoningResult(\n                turn_id=turn_id,\n                domain=domain,\n',
    '            result = ReasoningResult(\n                turn_id=turn_id,\n                intent=intent,\n                domain=domain,\n',
)
text = text.replace(
    '        result = ReasoningResult(\n            turn_id=turn_id,\n            domain=domain,\n',
    '        result = ReasoningResult(\n            turn_id=turn_id,\n            intent=intent,\n            domain=domain,\n',
)

backup = ENGINE.with_suffix(".py.bak_intent")
backup.write_text(original, encoding="utf-8")
ENGINE.write_text(text, encoding="utf-8")

print(f"Patched: {ENGINE}")
print(f"Backup:  {backup}")
print("\nRun tests next:")
print("  cd ~/Desktop/gpt_oss_psychiatry")
print("  source .venv/bin/activate")
print("  pytest -q")
print("  ruff check src tests")
print("  mypy src")
