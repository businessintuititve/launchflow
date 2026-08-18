"""Information-value questioning for psychiatric reasoning.

When data are insufficient, ask the smallest set of highest-discrimination
questions — i.e., questions that most separate the currently viable hypotheses.
"""

from pydantic import BaseModel

from ..models.disorder import DisorderRecord
from ..models.hypothesis import Hypothesis, HypothesisState
from ..models.patient import PatientState
from ..models.terminology import ConceptReference
from .differential import DifferentialGraph


class Question(BaseModel):
    """One information-value question."""

    question_id: str
    text: str
    target_concepts: list[ConceptReference]
    discriminates_between: list[str]
    rationale: str
    priority: int = 5


# High-value discriminating questions for the MDD space.
DEFAULT_MDD_QUESTIONS: list[Question] = [
    Question(
        question_id="q-mania-history",
        text="Establish whether there has ever been a period of unusually elevated, expansive, or irritable mood lasting "
             "at least several days, with decreased need for sleep or increased risky behavior?",
        target_concepts=[ConceptReference(system="DSM5_TR", code="F31.x", name="Bipolar and Related Disorders")],
        discriminates_between=["Major Depressive Disorder", "Bipolar depression"],
        rationale="A history of mania/hypomania shifts the diagnosis from unipolar MDD toward a "
                  "bipolar spectrum disorder and changes treatment risk profile.",
        priority=1,
    ),
    Question(
        question_id="q-substance",
        text="Establish alcohol, cannabis, stimulant, and other substance exposure, and whether mood symptoms "
             "begin or worsen in close relation to substance use?",
        target_concepts=[ConceptReference(system="ICD10CM", code="F19.x", name="Substance-induced mood disorder")],
        discriminates_between=["Major Depressive Disorder", "Substance/medication-induced mood disorder"],
        rationale="Substance use can mimic or precipitate depressive symptoms and must be ruled out.",
        priority=2,
    ),
    Question(
        question_id="q-thyroid",
        text="Establish whether recent thyroid, anemia, or sleep-apnea evaluation has been performed, and whether symptoms such "
             "as fatigue, weight change, or sleepiness prominent?",
        target_concepts=[ConceptReference(system="SNOMED_CT", code="413185003", name="Hypothyroidism")],
        discriminates_between=["Major Depressive Disorder", "Medical mimics"],
        rationale="Hypothyroidism, anemia, and sleep apnea commonly mimic depression.",
        priority=3,
    ),
    Question(
        question_id="q-suicide",
        text="Establish whether the patient is having thoughts of self-harm or that they would be better off dead; "
             "if yes, determine whether there is a plan or intent.",
        target_concepts=[ConceptReference(system="CUSTOM", code="SUICIDALITY", name="Suicidality")],
        discriminates_between=["risk stratification"],
        rationale="Suicidality is a safety priority that interrupts normal diagnostic convergence.",
        priority=0,
    ),
]


def select_questions(
    disorders: list[DisorderRecord],
    patient: PatientState,
    limit: int = 3,
    safety_assessment_indicated: bool = False,
    answered_question_ids: set[str] | None = None,
    hypotheses: dict[str, Hypothesis] | None = None,
) -> list[Question]:
    """Return the highest-priority questions across active disorders that are not already answered."""

    answered_question_ids = answered_question_ids or set()
    hypotheses = hypotheses or {}
    answered_concepts = {
        obs.concept.urn
        for obs in patient.symptoms + patient.diagnoses + patient.prior_responses
    }

    # A branch/discriminating feature is not worth probing if the hypothesis it
    # belongs to has already been rejected, demoted, or is unmodeled.
    def _branch_is_viable(branch_concept_urn: str) -> bool:
        h = hypotheses.get(branch_concept_urn)
        if h is None:
            return True
        return h.state in {
            HypothesisState.UNRESOLVED,
            HypothesisState.ACTIVE,
            HypothesisState.REOPENED,
        }

    questions: list[Question] = []
    # Default discriminating questions. Suicide/self-harm assessment is not
    # universal; surface it only when the safety layer says assessment is indicated.
    for q in DEFAULT_MDD_QUESTIONS:
        if q.question_id == "q-suicide" and not safety_assessment_indicated:
            continue
        if q.question_id in answered_question_ids:
            continue
        if any(qc.urn in answered_concepts for qc in q.target_concepts):
            continue
        questions.append(q)

    # Disorder-specific discriminating features.
    for disorder in disorders:
        graph = DifferentialGraph(disorder)
        active = graph.active_branches(patient)
        for branch in active[:3]:
            if not _branch_is_viable(branch.disorder.urn):
                continue
            for feature in branch.discriminating_features[:2]:
                if not _branch_is_viable(feature.target_disorder.urn):
                    continue
                qid = f"q-{branch.disorder.code}-{feature.feature[:20]}"
                if qid in answered_question_ids:
                    continue
                questions.append(
                    Question(
                        question_id=qid,
                        text=f"Clarify/obtain: {feature.feature}.",
                        target_concepts=[branch.disorder],
                        discriminates_between=[disorder.concept.name, branch.disorder.name],
                        rationale=f"This feature {feature.direction}s the likelihood of {branch.disorder.name}.",
                        priority=branch.priority,
                    )
                )

    questions.sort(key=lambda q: q.priority)
    return questions[:limit]
