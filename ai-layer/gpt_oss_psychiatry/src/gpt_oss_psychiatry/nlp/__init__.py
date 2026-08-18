"""Deterministic clinical NLP layer (medspaCy ConText).

This package provides rule-based assertion detection — negation, uncertainty,
temporality, and experiencer — over clinical text. It is deliberately rule-based
and deterministic: no medically consequential assertion is produced by an LLM.
"""

from .assertion import (
    AssertionStatus,
    ClinicalAssertion,
    ClinicalNlp,
    get_clinical_nlp,
)

__all__ = [
    "AssertionStatus",
    "ClinicalAssertion",
    "ClinicalNlp",
    "get_clinical_nlp",
]
