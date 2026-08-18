"""Validation helpers for disorder seed records.

A disorder is not counted as implemented until it has the minimum canonical
schema populated and provenance attached.
"""

from ...models.disorder import DisorderRecord


class DisorderValidationError(Exception):
    """Raised when a disorder record does not meet the canonical schema minimum."""


MINIMUM_REQUIRED_FIELDS = {
    "diagnostic_criteria",
    "exclusion_criteria",
    "required_duration_days",
    "differential_diagnoses",
    "common_mimics",
    "assessment_instruments",
    "safety_considerations",
    "provenance",
    "version",
}


def validate_disorder_record(record: DisorderRecord) -> list[str]:
    """Return a list of validation warnings/errors for a disorder record."""
    errors: list[str] = []

    if record.unmodeled:
        errors.append("Disorder is marked as unmodeled candidate.")
        return errors

    if not record.diagnostic_criteria:
        errors.append("diagnostic_criteria is empty")
    if not record.exclusion_criteria:
        errors.append("exclusion_criteria is empty")
    duration_not_applicable = (
        "Due to Another Medical Condition" in record.concept.name
        or "Substance/Medication-Induced" in record.concept.name
    )
    if record.required_duration_days is None and not duration_not_applicable:
        errors.append("required_duration_days is not set")
    if not record.differential_diagnoses:
        errors.append("differential_diagnoses is empty")
    if not record.common_mimics:
        errors.append("common_mimics is empty")
    if not record.assessment_instruments:
        errors.append("assessment_instruments is empty")
    if not record.safety_considerations:
        errors.append("safety_considerations is empty")
    if not record.version:
        errors.append("version is empty")
    if not record.provenance or not record.provenance.source_type:
        errors.append("provenance is missing")

    # Ensure discriminating features are attached to differentials.
    for branch in record.differential_diagnoses:
        if not branch.discriminating_features:
            errors.append(
                f"Differential branch {branch.disorder.name} has no discriminating features"
            )

    return errors


def assert_valid(record: DisorderRecord) -> None:
    """Raise DisorderValidationError if the record is not valid for reasoning."""
    errors = validate_disorder_record(record)
    if errors:
        raise DisorderValidationError(f"Invalid disorder record {record.name}: {errors}")
