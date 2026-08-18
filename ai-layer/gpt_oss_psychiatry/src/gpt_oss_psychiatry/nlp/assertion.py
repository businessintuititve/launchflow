"""Clinical assertion detection using medspaCy ConText.

Substring keyword matching cannot distinguish "patient reports mania" from
"patient denies any history of mania" or "mother has mania". Both of the latter
must not place mania in the patient's active state. ConText is a published,
validated, rule-based algorithm for exactly this problem.

The pipeline is loaded lazily and cached, because importing spaCy is slow and
most reasoning turns do not need it until clinical text is present.
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel


class AssertionStatus(str, Enum):
    """How a mentioned clinical concept relates to the patient's current state."""

    PRESENT = "PRESENT"            # asserted about the patient, now
    ABSENT = "ABSENT"              # explicitly negated
    POSSIBLE = "POSSIBLE"          # hedged / under consideration
    HISTORICAL = "HISTORICAL"      # asserted about the patient, in the past
    FAMILY = "FAMILY"              # asserted about someone other than the patient
    HYPOTHETICAL = "HYPOTHETICAL"  # conditional / instructional


class ClinicalAssertion(BaseModel):
    """One concept mention with its ConText assertion status."""

    text: str
    category: str
    status: AssertionStatus
    start_char: int = 0
    end_char: int = 0
    is_negated: bool = False
    is_uncertain: bool = False
    is_historical: bool = False
    is_family: bool = False
    is_hypothetical: bool = False

    @property
    def concerns_patient(self) -> bool:
        """True when the mention is about this patient rather than a relative."""
        return not self.is_family

    @property
    def supports_current_state(self) -> bool:
        """True when the mention may enter the patient's active clinical state.

        Negated, family, hypothetical, and uncertain mentions are excluded.
        HISTORICAL is included: a past episode is still a fact about the patient
        and is diagnostically decisive for lifetime criteria such as mania.
        """
        return self.status in (AssertionStatus.PRESENT, AssertionStatus.HISTORICAL)


def _status_for(ent: Any) -> AssertionStatus:
    """Map medspaCy ConText attributes onto a single assertion status.

    Order matters: negation and experiencer dominate temporality, so
    "denies any history of mania" resolves to ABSENT rather than HISTORICAL.
    """
    if ent._.is_negated:
        return AssertionStatus.ABSENT
    if ent._.is_family:
        return AssertionStatus.FAMILY
    if ent._.is_hypothetical:
        return AssertionStatus.HYPOTHETICAL
    if ent._.is_uncertain:
        return AssertionStatus.POSSIBLE
    if ent._.is_historical:
        return AssertionStatus.HISTORICAL
    return AssertionStatus.PRESENT


class ClinicalNlp:
    """Rule-based clinical assertion engine backed by medspaCy ConText."""

    def __init__(self, target_rules: dict[str, list[str]] | None = None) -> None:
        self._nlp: Any = None
        # Literals are stored as sets so repeated registration is idempotent and
        # cannot grow the rule list without bound.
        self._target_rules: dict[str, set[str]] = {
            category: set(literals) for category, literals in (target_rules or {}).items()
        }

    def _ensure_loaded(self) -> Any:
        if self._nlp is not None:
            return self._nlp
        import medspacy
        from medspacy.ner import TargetRule

        # A blank English pipeline is sufficient; ConText and the target matcher
        # are rule-based and need no statistical model.
        nlp = medspacy.load(
            medspacy_enable=["medspacy_target_matcher", "medspacy_context"]
        )
        # ConText resolves modifier scope per sentence, so boundaries must be set.
        if "sentencizer" not in nlp.pipe_names:
            nlp.add_pipe("sentencizer", first=True)

        matcher = nlp.get_pipe("medspacy_target_matcher")
        rules = [
            TargetRule(literal, category)
            for category, literals in self._target_rules.items()
            for literal in literals
        ]
        if rules:
            matcher.add(rules)
        self._nlp = nlp
        return nlp

    def add_target_rules(self, category: str, literals: list[str]) -> None:
        """Register concept literals to detect under a category label.

        Registering literals that are already known is a no-op. Rebuilding the
        spaCy pipeline costs seconds, so it must only happen when the rule set
        genuinely changes.
        """
        existing = self._target_rules.setdefault(category, set())
        new_literals = set(literals) - existing
        if not new_literals:
            return
        existing |= new_literals
        # Invalidate the cached pipeline so the new rules take effect.
        self._nlp = None

    def annotate(self, text: str) -> list[ClinicalAssertion]:
        """Return assertion-tagged concept mentions found in `text`."""
        if not text.strip() or not self._target_rules:
            return []
        nlp = self._ensure_loaded()
        doc = nlp(text)
        assertions: list[ClinicalAssertion] = []
        for ent in doc.ents:
            assertions.append(
                ClinicalAssertion(
                    text=ent.text,
                    category=ent.label_,
                    status=_status_for(ent),
                    start_char=ent.start_char,
                    end_char=ent.end_char,
                    is_negated=bool(ent._.is_negated),
                    is_uncertain=bool(ent._.is_uncertain),
                    is_historical=bool(ent._.is_historical),
                    is_family=bool(ent._.is_family),
                    is_hypothetical=bool(ent._.is_hypothetical),
                )
            )
        return assertions

    def assertions_for(self, text: str, category: str) -> list[ClinicalAssertion]:
        """Return only the assertions matching a given category."""
        return [a for a in self.annotate(text) if a.category == category]


_DEFAULT_NLP: ClinicalNlp | None = None


def get_clinical_nlp(target_rules: dict[str, list[str]] | None = None) -> ClinicalNlp:
    """Return the process-wide clinical NLP engine, creating it on first use."""
    global _DEFAULT_NLP
    if _DEFAULT_NLP is None:
        _DEFAULT_NLP = ClinicalNlp(target_rules)
    elif target_rules:
        for category, literals in target_rules.items():
            _DEFAULT_NLP.add_target_rules(category, literals)
    return _DEFAULT_NLP
