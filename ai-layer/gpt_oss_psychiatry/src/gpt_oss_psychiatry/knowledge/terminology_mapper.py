"""Normalize free-text observations, symptoms, labs, and assessments to controlled terms.

Uses RxNorm (medication identity), SNOMED CT (clinical findings/symptoms), LOINC
(assessments/observations), and a small set of hard-coded CUSTOM fallbacks. The
mapper is intentionally conservative: if no controlled identifier can be retrieved,
the original text is preserved as a CUSTOM concept and flagged for review.
"""

from pathlib import Path

from ..models.assessment import AssessmentInstrument
from ..models.terminology import ConceptReference, TerminologySystem
from ..retrieval.loinc import LoincStore
from ..retrieval.rxnorm import RxNormStore
from ..retrieval.snomed_ct import SnomedCtStore


class TerminologyMapper:
    """Facade for terminology normalization across supported vocabularies."""

    def __init__(
        self,
        rxnorm_db: Path | None = None,
        loinc_db: Path | None = None,
        snomedct_db: Path | None = None,
        loinc_release: str = "unknown",
        rxnorm_release: str = "unknown",
        snomedct_release: str = "unknown",
    ) -> None:
        self.rxnorm = RxNormStore(rxnorm_db, rxnorm_release) if rxnorm_db else None
        self.loinc = LoincStore(loinc_db, loinc_release) if loinc_db else None
        self.snomedct = SnomedCtStore(snomedct_db, snomedct_release) if snomedct_db else None

    def normalize_assessment(self, text: str) -> AssessmentInstrument | None:
        """Return an AssessmentInstrument for a free-text assessment name if known."""
        if not self.loinc:
            return None
        rows = self.loinc.search(text, limit=5, classes=["SURVEY.MH", "SURVEY", "PANEL.MH"])
        if not rows:
            return None
        return self.loinc.instrument_from_loinc(rows[0])

    def normalize_observation(self, text: str) -> ConceptReference | None:
        """Return a controlled ConceptReference for an observation/symptom if known.

        SNOMED CT is preferred for clinical findings and symptoms; LOINC is used
        as a fallback for assessment/observation concepts.
        """
        if self.snomedct:
            # Constrain to clinical-state concept kinds. Unfiltered matching pulls
            # in organisms, colours, and body structures (e.g. "down" would match
            # "Down syndrome"), which is unsafe for patient-state inference.
            rows = self.snomedct.search(
                text, limit=5, semantic_tags=list(self.snomedct.CLINICAL_STATE_TAGS)
            )
            if rows:
                return self.snomedct.to_concept(rows[0])
        if self.loinc:
            rows = self.loinc.search(text, limit=5)
            if rows:
                return self.loinc.to_concept(rows[0])
        return None

    def normalize_medication(self, text: str) -> ConceptReference | None:
        """Return a controlled ConceptReference for a medication if known."""
        if not self.rxnorm:
            return None
        identity = self.rxnorm.build_identity(text)
        if identity is None or identity.ingredient is None:
            return None
        return identity.ingredient

    def custom_concept(self, text: str, concept_type: str = "observation") -> ConceptReference:
        """Fallback uncontrolled concept, preserved for review."""
        return ConceptReference(
            system=TerminologySystem.CUSTOM,
            code=f"{concept_type.upper()}:{text.lower().replace(' ', '_')[:40]}",
            name=text,
            display=text,
        )
