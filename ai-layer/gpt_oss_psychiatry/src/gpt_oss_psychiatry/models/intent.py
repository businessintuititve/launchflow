"""Pre-reasoning intent classification.

Intent is inferred before any clinical state is mutated. It determines whether
the psychiatric knowledge domain may be used for a question, whether a clinical
encounter may be initiated, and whether safety assessment is appropriate.
"""

from enum import Enum

from pydantic import BaseModel


class IntentMode(str, Enum):
    """User intent for a given turn."""

    META_SYSTEM = "META_SYSTEM"              # e.g. /reset, /audit, "what can you do"
    KNOWLEDGE_QUERY = "KNOWLEDGE_QUERY"        # factual lookup, e.g. "what are DSM criteria for MDD?"
    EDUCATIONAL = "EDUCATIONAL"              # teaching/explanation, e.g. "explain bipolar I vs II"
    CLINICAL_CASE = "CLINICAL_CASE"          # clinician presenting a patient vignette
    PERSONAL_CLINICAL = "PERSONAL_CLINICAL"  # user describing their own symptoms for assessment
    MEDICATION_INFORMATION = "MEDICATION_INFORMATION"  # general medication query, e.g. "what is sertraline?"
    UNKNOWN = "UNKNOWN"


class IntentInference(BaseModel):
    """Result of conservative intent inference at the pre-reasoning layer."""

    intent: IntentMode = IntentMode.UNKNOWN
    confidence: str = "low"  # low, medium, high
    reason: str = ""
    requires_clarification: bool = False
    clarification_prompt: str = ""

    def is_clinical_encounter(self) -> bool:
        """Clinician-CDS mode: only explicit clinical cases may mutate clinical state.

        PERSONAL_CLINICAL remains in the enum for compatibility but is disabled
        as an operating mode in this build.
        """
        return self.intent == IntentMode.CLINICAL_CASE

    def allows_domain_knowledge(self) -> bool:
        """Domain knowledge may be used to answer factual/educational queries."""
        return self.intent in (
            IntentMode.KNOWLEDGE_QUERY,
            IntentMode.EDUCATIONAL,
            IntentMode.CLINICAL_CASE,
            IntentMode.PERSONAL_CLINICAL,
            IntentMode.MEDICATION_INFORMATION,
        )
