"""Uniform disorder registry.

Every psychiatric disorder the engine is allowed to reason about is registered
here with the same canonical schema. Disorders that are referenced in
DifferentialBranch or mimic lists but not yet modeled are tracked as
UNMODELED_CANDIDATE entries so the engine can keep them inert and auditable.
"""

from ...models.disorder import DisorderRecord
from ...models.terminology import ConceptReference
from .bipolar import build_bipolar_record
from .depressive import (
    build_depressive_disorder_due_to_another_medical_condition_record,
    build_disruptive_mood_dysregulation_disorder_record,
    build_persistent_depressive_disorder_record,
    build_premenstrual_dysphoric_disorder_record,
    build_substance_medication_induced_depressive_disorder_record,
)
from .mdd import build_mdd_record
from .validators import validate_disorder_record

# Disorder batch modules (depressive, anxiety, trauma, etc.) will be registered
# here as they are validated. Import and register new batches below.


class DisorderRegistry:
    """Stores canonical disorder records and unmodeled candidate concepts."""

    def __init__(self, *, strict_validation: bool = False) -> None:
        self._records: dict[str, DisorderRecord] = {}
        self._unmodeled: dict[str, ConceptReference] = {}
        self._validation_errors: dict[str, list[str]] = {}
        self._strict = strict_validation

    def register(self, record: DisorderRecord) -> DisorderRecord:
        """Register a modeled disorder and capture any schema-validation gaps."""
        errors = validate_disorder_record(record)
        if errors and self._strict:
            from .validators import DisorderValidationError
            raise DisorderValidationError(f"Cannot register invalid {record.name}: {errors}")
        if errors:
            self._validation_errors[record.concept.urn] = errors
        self._records[record.concept.urn] = record
        # If this disorder was previously an unmodeled candidate, promote it.
        self._unmodeled.pop(record.concept.urn, None)
        return record

    def register_unmodeled_candidate(self, concept: ConceptReference) -> None:
        """Track a referenced disorder that has not yet been modeled."""
        if concept.urn not in self._records:
            self._unmodeled[concept.urn] = concept

    def get(self, urn: str) -> DisorderRecord | None:
        """Return a modeled disorder, or None if only an unmodeled candidate."""
        return self._records.get(urn)

    def get_by_name(self, name: str) -> DisorderRecord | None:
        for r in self._records.values():
            if r.concept.name == name or name in r.aliases:
                return r
        return None

    def records(self) -> list[DisorderRecord]:
        return list(self._records.values())

    def validation_errors(self) -> dict[str, list[str]]:
        """URN -> schema-validation warnings for registered records."""
        return dict(self._validation_errors)

    def unmodeled_candidates(self) -> list[ConceptReference]:
        return list(self._unmodeled.values())

    def all_concepts(self) -> dict[str, ConceptReference]:
        """URN -> concept for both modeled and unmodeled candidates."""
        concepts = {urn: r.concept for urn, r in self._records.items()}
        concepts.update(self._unmodeled)
        return concepts


def build_default_registry() -> DisorderRegistry:
    """Build the registry with the initial validated disorder set."""
    registry = DisorderRegistry()

    # Modeled disorders (validated seed builders).
    # Add validated disorder batches here as they are authored and reviewed.
    registry.register(build_mdd_record())
    registry.register(build_bipolar_record())

    # Depressive disorders batch
    registry.register(build_persistent_depressive_disorder_record())
    registry.register(build_disruptive_mood_dysregulation_disorder_record())
    registry.register(build_premenstrual_dysphoric_disorder_record())
    registry.register(build_substance_medication_induced_depressive_disorder_record())
    registry.register(build_depressive_disorder_due_to_another_medical_condition_record())

    # Capture any unmodeled candidates referenced by modeled disorders.
    for record in registry.records():
        for branch in record.differential_diagnoses:
            registry.register_unmodeled_candidate(branch.disorder)
        for mimic in record.common_mimics:
            registry.register_unmodeled_candidate(mimic.condition)

    return registry
