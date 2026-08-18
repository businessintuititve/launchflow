"""Disorder-specific evaluation logic registered against the disorder registry.

The psychiatry controller must treat every disorder uniformly. Disorder-specific
scoring rules live here and are attached to registry records by name/URN so the
engine can iterate over all disorders without hard-coding MDD/bipolar logic.
"""

from collections.abc import Callable
from typing import Any

from ..models.disorder import DisorderRecord
from ..models.hypothesis import Hypothesis, HypothesisState, LicensingEvent
from ..models.patient import PatientState
from ..nlp import AssertionStatus, get_clinical_nlp
from .differential import DifferentialGraph

MANIA_TERMS = [
    "manic", "mania", "hypomanic", "hypomania", "racing thoughts",
    "decreased need for sleep", "no need for sleep", "barely slept",
    "barely sleep", "didn't sleep", "did not sleep", "grandiose", "grandiosity",
    "reckless", "impulsive", "shopping spree", "spending spree",
    "spent a lot of money", "energetic", "full of energy", "irritable",
]


def evaluate_mdd(
    disorder: DisorderRecord,
    hypothesis: Hypothesis,
    patient: PatientState,
    text: str,
    graph: DifferentialGraph,
    turn_id: str,
) -> None:
    """Heuristic MDD evaluator: 5+ symptoms with core mood/anhedonia, no mimic signal."""
    mdd_obs = [obs for obs in patient.symptoms if obs.value == "present"]
    has_mood = any("depressed mood" in obs.concept.name for obs in mdd_obs)
    has_anhedonia = any("interest" in obs.concept.name for obs in mdd_obs)
    core_present = has_mood or has_anhedonia

    # Simple mimic/rule-out signal check from free text and observations.
    mimic_keywords = [
        "prednisone", "corticosteroid", "steroid", "antidepressant", "stimulant",
        "amphetamine", "cocaine", "methamphetamine", "interferon", "levodopa",
        "alcohol", "drinking", "cocaine", "meth", "opioid", "heroin", "substance",
        "hypothyroid", "thyroid", "anemia", "b12", "vitamin b12", "sleep apnea",
        "apnea", "hypopnea", "cold all the time", "hair loss", "weight gain",
    ]
    combined = f"{text} {' '.join(o.concept.name.lower() for o in mdd_obs)}".lower()
    mimic_present = any(kw in combined for kw in mimic_keywords)

    if len(mdd_obs) >= 5 and core_present and not mimic_present and hypothesis.state != HypothesisState.ACTIVE:
        hypothesis.transition(
            HypothesisState.ACTIVE,
            reason=f"{len(mdd_obs)} MDD-suggestive symptoms reported with core mood/anhedonia.",
            licensing_event=LicensingEvent.NEW_SYMPTOM,
            evidence=[obs.provenance for obs in mdd_obs[:5]],
            triggered_by="patient_input",
        )
    elif hypothesis.state == HypothesisState.UNRESOLVED and len(mdd_obs) > 0:
        status = "mimic/rule-out signal present; more history needed" if mimic_present else "insufficient symptoms"
        hypothesis.transition(
            HypothesisState.UNRESOLVED,
            reason=f"MDD remains unresolved: {status}.",
            licensing_event=LicensingEvent.NEW_SYMPTOM,
            evidence=[obs.provenance for obs in mdd_obs[:3]],
            triggered_by="patient_input",
        )


def evaluate_bipolar(
    disorder: DisorderRecord,
    hypothesis: Hypothesis,
    patient: PatientState,
    text: str,
    graph: DifferentialGraph,
    turn_id: str,
) -> None:
    """Assertion-aware bipolar evaluator.

    A mania mention only activates the bipolar hypothesis when ConText asserts it
    about *this* patient and is not negated or hypothetical. HISTORICAL mentions
    do activate, because lifetime history of mania is the defining criterion.
    An explicitly negated mention is affirmative evidence against bipolar.
    """
    nlp = get_clinical_nlp({"MANIA": MANIA_TERMS})
    assertions = nlp.assertions_for(text, "MANIA")

    has_mania_signal = any(a.supports_current_state for a in assertions)
    # A negation that concerns the patient (not a relative) rules mania out.
    negated_mania = any(
        a.status == AssertionStatus.ABSENT and a.concerns_patient for a in assertions
    )

    # An explicit "no" answer to the lifetime-mania screening question is also
    # recorded as a structured observation by the controller.
    all_observations = (
        patient.symptoms + patient.diagnoses + patient.prior_responses + patient.functional_status
    )
    denies_lifetime_mania = negated_mania or any(
        o.concept.urn == disorder.concept.urn and str(o.value).lower() == "absent"
        for o in all_observations
    )

    if has_mania_signal and hypothesis.state != HypothesisState.ACTIVE:
        hypothesis.transition(
            HypothesisState.ACTIVE,
            reason="Mania/hypomania signal detected; bipolar spectrum remains active.",
            licensing_event=LicensingEvent.NEW_SYMPTOM,
            triggered_by="patient_input",
        )
        return

    if denies_lifetime_mania and not has_mania_signal and hypothesis.state in (
        HypothesisState.UNRESOLVED,
        HypothesisState.ACTIVE,
    ):
        hypothesis.transition(
            HypothesisState.REJECTED,
            reason="Patient denies lifetime mania/hypomania; bipolar spectrum not supported for current depressive presentation.",
            licensing_event=LicensingEvent.NEW_HISTORY,
            triggered_by="patient_input",
        )


# URN or canonical name -> evaluator function.
Evaluator = Callable[..., Any]
_EVALUATORS: dict[str, Evaluator] = {
    "Major Depressive Disorder": evaluate_mdd,
    "F32.x/F33.x": evaluate_mdd,
    "Bipolar and Related Disorders": evaluate_bipolar,
    "F31.x": evaluate_bipolar,
}


def evaluator_for(disorder: DisorderRecord) -> Evaluator | None:
    """Return the registered evaluator for a disorder, if one exists."""
    return _EVALUATORS.get(disorder.concept.name) or _EVALUATORS.get(disorder.concept.code)


def register_evaluator(disorder: DisorderRecord, fn: Evaluator) -> None:
    _EVALUATORS[disorder.concept.urn] = fn
    _EVALUATORS[disorder.concept.name] = fn
    _EVALUATORS[disorder.concept.code] = fn


def has_evaluator(disorder: DisorderRecord) -> bool:
    return evaluator_for(disorder) is not None
