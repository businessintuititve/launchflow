"""Reasoning controller: integrates safety, evidence sufficiency, and hypotheses."""

import re
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from ..audit.log import AuditLogger
from ..knowledge.base import KnowledgeBase
from ..models.disorder import DisorderRecord
from ..models.hypothesis import (
    EvidenceSufficiencyGate,
    Hypothesis,
    HypothesisState,
    LicensingEvent,
)
from ..models.intent import IntentInference, IntentMode
from ..models.patient import PatientObservation, PatientState
from ..models.provenance import ProvenanceRecord, SourceType
from ..models.safety import (
    PriorityLevel,
    RiskFinding,
    SafetyCheck,
    SafetyFlag,
)
from ..models.terminology import ConceptReference, TerminologySystem
from ..nlp import ClinicalAssertion, get_clinical_nlp
from .calibration import CalibrationEventType, CalibrationLog
from .differential import DifferentialGraph
from .disorder_evaluators import evaluator_for
from .questions import Question, select_questions


class InterviewMode(str, Enum):
    """How the controller should surface missing clinical information."""

    PATIENT_INTERVIEW = "PATIENT_INTERVIEW"
    CLINICIAN_CDS = "CLINICIAN_CDS"

SAFETY_KEYWORDS: dict[SafetyFlag, list[str]] = {
    SafetyFlag.SUICIDALITY: [
        "suicide", "suicidal", "kill myself", "killing myself", "end my life",
        "take my own life", "better off dead", "want to die", "wish i was dead",
        "don't want to be here anymore", "do not want to be alive",
    ],
    # Bare "kill" is deliberately excluded: it matches "skill", "killing time",
    # and "that headache was killing me". Homicidality requires an object.
    # Inflected forms are listed explicitly rather than matched by a loose regex,
    # so the trigger set stays auditable and a missed form is visible in review.
    SafetyFlag.HOMICIDALITY: [
        "kill someone", "kill somebody", "kill him", "kill her", "kill them",
        "killing someone", "killing somebody", "killing him", "killing her",
        "killing them",
        "hurt someone", "hurt somebody", "hurting someone", "hurting somebody",
        "harm someone", "harm somebody", "harming someone", "harming somebody",
        "homicide", "homicidal", "violent thoughts", "thoughts of violence",
    ],
    SafetyFlag.SELF_HARM: [
        "cut myself", "cutting myself", "self-harm", "self harm",
        "burn myself", "burning myself", "hurt myself on purpose",
    ],
    SafetyFlag.MANIA: [
        "manic", "mania", "hypomanic", "hypomania",
        "racing thoughts", "racing thought",
        "no sleep", "didn't sleep", "did not sleep", "barely slept", "barely sleep",
        "grandiose", "reckless", "energetic", "full of energy",
        "spent a lot", "shopping spree", "impulsive",
        "irritable", "irritable",
    ],
    SafetyFlag.PSYCHOSIS: ["hearing voices", "hallucination", "delusion", "paranoid"],
    SafetyFlag.INTOXICATION: ["overdose", "intoxicated", "drugged"],
    SafetyFlag.WITHDRAWAL: ["withdrawal", "detox"],
}

# Flattened phrase list registered with the clinical NLP layer so ConText can
# assign negation/experiencer/temporality to safety mentions.
_ALL_SAFETY_PHRASES = sorted({kw for kws in SAFETY_KEYWORDS.values() for kw in kws})

MDD_CONCEPT = ConceptReference(
    system=TerminologySystem.DSM5_TR,
    code="F32.x/F33.x",
    name="Major Depressive Disorder",
    display="Major Depressive Disorder",
)

BIPOLAR_CONCEPT = ConceptReference(
    system=TerminologySystem.DSM5_TR,
    code="F31.x",
    name="Bipolar and Related Disorders",
    display="Bipolar and Related Disorders",
)


class DomainActivationStatus(BaseModel):
    """Result of the domain/encounter activation gate."""

    intent: IntentMode = IntentMode.UNKNOWN
    domain_active: bool = False
    psychiatric_encounter_active: bool = False
    safety_assessment_indicated: bool = False
    safety_interrupt: bool = False
    reason: str = ""
    licensing_event: LicensingEvent | None = None


class ReasoningResult(BaseModel):
    """Structured output of one reasoning turn."""

    turn_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    mode: InterviewMode = InterviewMode.CLINICIAN_CDS
    intent: IntentInference = Field(default_factory=IntentInference)
    domain: DomainActivationStatus
    safety: SafetyCheck
    hypotheses: list[Hypothesis]
    evidence_gaps: list[EvidenceSufficiencyGate]
    questions: list[Question]
    data_requests: list[str] = Field(default_factory=list)
    clinical_action_allowed: bool = False
    clinical_action_reason: str = ""
    retrieval_requests: list[str] = Field(default_factory=list)
    response_text: str = ""
    calibration: dict[str, Any] = Field(default_factory=dict)


class ReasoningSession:
    """Controller that applies the evidence sufficiency gate and hypothesis state engine."""

    def __init__(
        self,
        knowledge: KnowledgeBase,
        audit_logger: AuditLogger,
        patient: PatientState | None = None,
    ) -> None:
        self.knowledge = knowledge
        self.audit = audit_logger
        self.patient = patient or PatientState()
        # Load all modeled disorders from the registry plus any unmodeled candidates.
        self.disorders: list[DisorderRecord] = list(knowledge.registry.records())
        self.graphs = {d.concept.urn: DifferentialGraph(d) for d in self.disorders}
        self.hypotheses: dict[str, Hypothesis] = {}
        self.turn_count = 0
        self.calibration = CalibrationLog()
        self.psychiatric_domain_active = False
        self.asked_question_ids: set[str] = set()
        self.answered_question_ids: set[str] = set()
        self._last_asked_questions: list[Question] = []
        self._init_default_hypotheses()
        # Track unmodeled candidates from differential/mimic references.
        for concept in knowledge.registry.unmodeled_candidates():
            self._ensure_hypothesis(
                concept,
                hypothesis_type="unmodeled_candidate",
                state=HypothesisState.UNMODELED_CANDIDATE,
                turn_id="init",
            )

    def _init_default_hypotheses(self) -> None:
        """Create dormant hypotheses for every seeded disorder and its differential branches.

        Hypotheses remain DORMANT until the psychiatric domain is activated by user
        intent or clinical evidence; only then do they transition to UNRESOLVED.
        """
        for disorder in self.disorders:
            self._ensure_hypothesis(
                disorder.concept,
                hypothesis_type="disorder",
                state=HypothesisState.DORMANT,
                turn_id="init",
            )
            for branch in disorder.differential_diagnoses:
                self._ensure_hypothesis(
                    branch.disorder,
                    hypothesis_type="differential",
                    state=HypothesisState.DORMANT,
                    turn_id="init",
                )

    def _ensure_hypothesis(
        self,
        concept: ConceptReference,
        hypothesis_type: str,
        state: HypothesisState = HypothesisState.UNRESOLVED,
        turn_id: str = "init",
    ) -> Hypothesis:
        if concept.urn in self.hypotheses:
            return self.hypotheses[concept.urn]
        h = Hypothesis(
            hypothesis_id=concept.urn,
            concept=concept,
            hypothesis_type=hypothesis_type,
            state=state,
        )
        self.hypotheses[concept.urn] = h
        self.audit.log_event("hypothesis_created", {"hypothesis": h.model_dump()})
        self.calibration.record(
            CalibrationEventType.BRANCH_CREATED,
            turn_id=turn_id,
            hypothesis_id=h.hypothesis_id,
            reason=f"Created {hypothesis_type} hypothesis for {concept.name}",
        )
        return h

    def _check_safety(self, text: str) -> SafetyCheck:
        """Scan input for safety signals with word-boundary and assertion awareness.

        Two failure modes are guarded against. Substring matching without word
        boundaries turns "skill" into a homicidality alert. Matching without
        assertion context turns "denies suicidal ideation" into a crisis alert.
        Both produce alert fatigue, which is itself a patient-safety hazard.

        Detected signals are always recorded. Assertion context only decides
        whether a signal escalates to an interrupt, and every suppression is
        written to the audit log.
        """
        triggered: list[RiskFinding] = []
        text_l = text.lower()

        for flag, keywords in SAFETY_KEYWORDS.items():
            matched_kw = next(
                (kw for kw in keywords if re.search(rf"(?<!\w){re.escape(kw)}(?!\w)", text_l)),
                None,
            )
            if matched_kw is None:
                continue

            assertion = self._assert_safety_phrase(text, matched_kw)
            # Absent an assertion the mention is treated as asserted: a missed
            # true positive is far worse than a false one for safety signals.
            counts = assertion is None or assertion.supports_current_state
            suppression = (
                ""
                if counts or assertion is None
                else f"Mention is {assertion.status.value.lower()}; not asserted of patient now."
            )
            level = (
                PriorityLevel.URGENT
                if flag in (SafetyFlag.SUICIDALITY, SafetyFlag.HOMICIDALITY)
                else PriorityLevel.ELEVATED
            )
            triggered.append(
                RiskFinding(
                    flag=flag,
                    level=level,
                    description=f"Phrase '{matched_kw}' triggered {flag.value} safety flag.",
                    source_observation=text,
                    assertion_status=assertion.status.value if assertion else "PRESENT",
                    counts_toward_interrupt=counts,
                    suppression_reason=suppression,
                    provenance=ProvenanceRecord(
                        claim=f"Safety flag {flag.value} triggered by user input.",
                        status="SUPPORTED",
                        source_type=SourceType.PATIENT_REPORTED,
                        evidence_level="UNKNOWN",
                        confidence="established",
                    ),
                )
            )
            if not counts:
                self.audit.log_event(
                    "safety_signal_suppressed",
                    {
                        "flag": flag.value,
                        "phrase": matched_kw,
                        "assertion": assertion.status.value if assertion else "UNKNOWN",
                        "text": text,
                    },
                )

        # Only assertion-supported findings may raise the priority level.
        priorities = [t.level for t in triggered if t.counts_toward_interrupt]
        highest = min(priorities) if priorities else None
        return SafetyCheck(signals=triggered, highest_priority=highest)

    def _assert_safety_phrase(self, text: str, phrase: str) -> ClinicalAssertion | None:
        """Return the ConText assertion for a matched safety phrase, if available."""
        try:
            nlp = get_clinical_nlp({"SAFETY": _ALL_SAFETY_PHRASES})
            for assertion in nlp.assertions_for(text, "SAFETY"):
                if phrase in assertion.text.lower() or assertion.text.lower() in phrase:
                    return assertion
        except Exception as exc:  # noqa: BLE001
            # Never let an NLP failure hide a safety signal; fall back to
            # treating the mention as asserted.
            self.audit.log_event("safety_assertion_error", {"error": str(exc)})
        return None

    # Heuristic answer detection for yes/no screening questions. These patterns are
    # intentionally conservative; a clear affirmative/negative answer to the most
    # recent high-value question is recorded so the same question is not re-asked.
    _NEGATIVE_ANSWERS = (
        "no", "nope", "not ever", "no not ever", "never", "none", "not at all",
        "not really", "not that i know of", "not that i know", "no way", "nah",
    )
    _POSITIVE_ANSWERS = (
        "yes", "yeah", "yep", "yup", "sure", "absolutely", "definitely", "indeed",
    )

    def _looks_negative(self, text: str) -> bool:
        normalized = " ".join(text.lower().strip(".!?,").split())
        return normalized in self._NEGATIVE_ANSWERS or text.lower().strip().startswith(("no ", "no,", "nope", "never", "none", "not "))

    def _looks_positive(self, text: str) -> bool:
        normalized = " ".join(text.lower().strip(".!?,").split())
        return normalized in self._POSITIVE_ANSWERS or text.lower().strip().startswith(("yes ", "yes,", "yeah", "yep", "yup"))

    def _record_question_responses(self, text: str, turn_id: str) -> None:
        """Record clear yes/no answers to the previous turn's screening questions."""
        if not self._last_asked_questions:
            return
        is_negative = self._looks_negative(text)
        is_positive = self._looks_positive(text)
        if not is_negative and not is_positive:
            return
        # Avoid misclassifying long narrative answers as yes/no responses to the top question.
        normalized = " ".join(text.lower().strip(".!?,").split())
        exact_pattern = normalized in self._NEGATIVE_ANSWERS or normalized in self._POSITIVE_ANSWERS
        if len(text.strip()) > 60 and not exact_pattern:
            return

        # Match the answer to the highest-priority pending question that has not
        # already been answered.
        question = next(
            (q for q in self._last_asked_questions if q.question_id not in self.answered_question_ids),
            self._last_asked_questions[0],
        )
        value = "present" if is_positive else "absent"
        self.answered_question_ids.add(question.question_id)

        if not question.target_concepts:
            return
        concept = question.target_concepts[0]
        observation = PatientObservation(
            concept=concept,
            value=value,
            source_text=text,
            provenance=ProvenanceRecord(
                claim=f"{concept.display or concept.name} = {value}",
                status="SUPPORTED",
                source_type=SourceType.PATIENT_REPORTED,
                evidence_level="UNKNOWN",
                confidence="established",
            ),
        )
        # Historical screening responses are kept separate from current symptoms/diagnoses.
        self.patient.prior_responses.append(observation)
        self.audit.log_event(
            "question_answer_recorded",
            {"turn_id": turn_id, "question_id": question.question_id, "value": value},
        )

    # Domain activation triggers. The psychiatric domain is activated when the user
    # explicitly requests psychiatric/medical assessment OR the input contains
    # sufficient clinical evidence to justify a clinical encounter. Safety signals
    # (suicide/homicide/etc.) always activate the domain.
    # General clinical intent
    _DOMAIN_REQUEST_KEYWORDS = [
        "assess", "assessment",
        "evaluate", "evaluation",
        "diagnose", "diagnosis",
        "screen", "screening",
        "differential",
        "clinical reasoning",
        "synthesize",
    ]

    _PSYCHIATRIC_KEYWORDS = [
        "depression", "depressed", "mdd",
        "bipolar", "mania", "manic", "hypomania",
        "anxiety", "ptsd", "adhd",
        "suicidal", "self-harm",
        "hallucination", "delusion", "paranoid",
    ]

    _CARDIAC_KEYWORDS = [
        "chest pain", "angina", "dyspnea",
        "palpitations", "syncope",
        "coronary", "myocardial infarction",
    ]

    def _domain_activation_triggered(self, text: str, safety: SafetyCheck) -> bool:
        """Return True if the input should activate the psychiatric domain."""
        if safety.triggered:
            return True
        text_l = text.lower()
        return (
            any(kw in text_l for kw in self._DOMAIN_REQUEST_KEYWORDS)
            or any(kw in text_l for kw in self._DOMAIN_CLINICAL_KEYWORDS)
        )

    def _activate_domain(
        self,
        text: str,
        turn_id: str,
        reason: str,
        licensing_event: LicensingEvent,
    ) -> DomainActivationStatus:
        """Transition all DORMANT hypotheses to UNRESOLVED and mark domain active."""
        if self.psychiatric_domain_active:
            return DomainActivationStatus(
                domain_active=True,
                psychiatric_encounter_active=True,
                reason="Psychiatric domain already active.",
            )
        self.psychiatric_domain_active = True
        for h in self.hypotheses.values():
            if h.state == HypothesisState.DORMANT:
                h.transition(
                    HypothesisState.UNRESOLVED,
                    reason=f"Psychiatric domain activated; hypothesis licensed for evaluation: {reason}",
                    licensing_event=licensing_event,
                    triggered_by="domain_activation_gate",
                )
        self.audit.log_event(
            "domain_activated",
            {"turn_id": turn_id, "reason": reason, "trigger_input": text},
        )
        self.calibration.record(
            CalibrationEventType.DOMAIN_ACTIVATED,
            turn_id=turn_id,
            reason=reason,
        )
        return DomainActivationStatus(
            domain_active=True,
            psychiatric_encounter_active=True,
            reason=reason,
            licensing_event=licensing_event,
        )

    def _evaluate_domain_activation(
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

        # General clinical request: activate clinical reasoning, but NOT psychiatry.
        if any(keyword in text_l for keyword in self._DOMAIN_REQUEST_KEYWORDS):
             return DomainActivationStatus(
                 domain_active=True,
                 psychiatric_encounter_active=False,
                 reason="General clinical reasoning requested.",
             )

        # Psychiatric content specifically activates the psychiatric hypothesis engine.
        if any(keyword in text_l for keyword in self._PSYCHIATRIC_KEYWORDS):
            return self._activate_domain(
                text,
                turn_id,
                reason="Psychiatric clinical evidence detected.",
                licensing_event=LicensingEvent.DOMAIN_ACTIVATION,
            )

        return DomainActivationStatus(
            domain_active=False,
            psychiatric_encounter_active=False,
            reason="No psychiatric intent or clinical evidence detected; generic conversation.",
        )

    def _extract_observations(self, text: str) -> list[PatientObservation]:
        """Very simple keyword-based observation extraction for the prototype."""
        observations: list[PatientObservation] = []
        symptom_map = {
            "depressed mood": "depressed mood",
            "sad": "depressed mood",
            "depressed": "depressed mood",
            "anhedonia": "loss of interest or pleasure",
            "no interest": "loss of interest or pleasure",
            "loss of interest": "loss of interest or pleasure",
            "can't sleep": "insomnia",
            "trouble sleeping": "insomnia",
            "insomnia": "insomnia",
            "sleeping too much": "hypersomnia",
            "fatigue": "fatigue",
            "no energy": "fatigue",
            "low energy": "fatigue",
            "exhausted": "fatigue",
            "concentration": "poor concentration",
            "concentrate": "poor concentration",
            "worthless": "feelings of worthlessness",
            "guilty": "excessive guilt",
            "appetite": "appetite change",
            "weight loss": "weight change",
            "lost weight": "weight change",
            "weight gain": "weight change",
            "psychomotor": "psychomotor change",
            "agitated": "psychomotor agitation",
            "slowed": "psychomotor retardation",
            "suicide": "suicidal ideation",
            "kill myself": "suicidal ideation",
            "better off dead": "suicidal ideation",
        }
        text_l = text.lower()
        for keyword, symptom in symptom_map.items():
            if keyword in text_l:
                # Prefer a controlled LOINC/RxNorm concept when terminology is configured.
                if self.knowledge.mapper is not None:
                    controlled = self.knowledge.mapper.normalize_observation(symptom)
                    concept = controlled or ConceptReference(
                        system=TerminologySystem.CUSTOM,
                        code=f"SYM-{symptom.replace(' ', '_').upper()}",
                        name=symptom,
                        display=symptom,
                    )
                else:
                    concept = ConceptReference(
                        system=TerminologySystem.CUSTOM,
                        code=f"SYM-{symptom.replace(' ', '_').upper()}",
                        name=symptom,
                        display=symptom,
                    )
                observations.append(
                    PatientObservation(
                        concept=concept,
                        value="present",
                        source_text=text,
                        provenance=ProvenanceRecord(
                            claim=f"Patient reports: {symptom}",
                            status="SUPPORTED",
                            source_type=SourceType.PATIENT_REPORTED,
                            evidence_level="UNKNOWN",
                            confidence="established",
                        ),
                    )
                )
        return observations

    def _evaluate_hypotheses(self, turn_id: str, text: str) -> None:
        """Update hypothesis states based on current observations and knowledge.

        Each modeled disorder may have a registered evaluator; all disorders are
        scored against their differential graph uniformly.
        """
        for disorder in self.disorders:
            h = self.hypotheses.get(disorder.concept.urn)
            if h is None:
                continue
            # Unmodeled candidates must never enter normal scored states.
            if h.state == HypothesisState.UNMODELED_CANDIDATE:
                continue
            fn = evaluator_for(disorder)
            if fn is not None:
                fn(disorder, h, self.patient, text, self.graphs[disorder.concept.urn], turn_id)

            # Score differential branches using the disorder's own graph.
            graph = self.graphs[disorder.concept.urn]
            for branch in disorder.differential_diagnoses:
                branch_h = self.hypotheses.get(branch.disorder.urn)
                if not branch_h or branch_h.state == HypothesisState.UNMODELED_CANDIDATE:
                    continue
                score = graph.score_branch(branch, self.patient)
                if score < -1.0 and branch_h.state in (HypothesisState.UNRESOLVED, HypothesisState.ACTIVE):
                    old_state = branch_h.state
                    branch_h.transition(
                        HypothesisState.DEMOTED,
                        reason=f"Observations argue against this differential (score {score:.1f}).",
                        licensing_event=LicensingEvent.NEW_HISTORY,
                        triggered_by="patient_input",
                    )
                    self.calibration.record(
                        CalibrationEventType.BRANCH_DEMOTED,
                        turn_id=turn_id,
                        hypothesis_id=branch_h.hypothesis_id,
                        reason="Differential branch demoted by discriminating evidence",
                        detail={"from_state": old_state.value, "score": score},
                    )

    def _run_evidence_gate(self, claim: str, required: list[SourceType]) -> EvidenceSufficiencyGate:
        """Prototype gate: checks whether the knowledge base can support a claim."""
        gate = EvidenceSufficiencyGate(
            claim=claim,
            required_source_types=[s.value for s in required],
        )
        # Minimal implementation: if claim concerns a known medication, mark terminology supported.
        for name in self.knowledge.medications.identities:
            if name in claim.lower():
                med = self.knowledge.get_medication(name)
                if med:
                    gate.retrieved_sources.append(med.provenance)
                    gate.status = "SUPPORTED"
        if not gate.retrieved_sources:
            gate.status = "EVIDENCE_GAP"
            gate.missing_sources = list(gate.required_source_types)
        return gate

    def process_input(self, text: str) -> ReasoningResult:
        """Process one user turn through the full reasoning pipeline."""
        self.turn_count += 1
        turn_id = f"turn-{self.turn_count:04d}"
        self.audit.log_event("user_input", {"turn_id": turn_id, "text": text})

        # 0. Safety layer (runs before domain gate; imminent-risk language can
        # independently activate the safety pathway).
        safety = self._check_safety(text)

        # 1. Domain/encounter activation gate.
        domain = self._evaluate_domain_activation(text, safety, turn_id)

        if not domain.psychiatric_encounter_active and not safety.is_interrupt():
            # Generic conversation: no psychiatric hypotheses, questions, retrieval,
            # or clinical action may be emitted.
            result = ReasoningResult(
                turn_id=turn_id,
                mode=InterviewMode.CLINICIAN_CDS,
                domain=domain,
                safety=safety,
                hypotheses=list(self.hypotheses.values()),
                evidence_gaps=[],
                questions=[],
                clinical_action_allowed=False,
                clinical_action_reason="Psychiatric domain inactive; normal conversation.",
                response_text="",
                calibration=self.calibration.snapshot(turn_id, list(self.hypotheses.values()), []),
            )
            self.audit.log_event("reasoning_result", {"result": result.model_dump()})
            return result

        # 1b. If the user is answering a previous screening question, record it before
        # extracting observations so the same question is not re-asked.
        self._record_question_responses(text, turn_id)

        # 2. Extract observations and update patient state (only after domain activation).
        observations = self._extract_observations(text)
        for obs in observations:
            self.patient.symptoms.append(obs)
        self.audit.log_event("observations_extracted", {"count": len(observations)})

        # 3. Evaluate hypotheses
        self._evaluate_hypotheses(turn_id, text)

        # 3b. Safety findings can license/reopen differential branches.
        for finding in safety.triggered:
            if finding.flag == SafetyFlag.MANIA:
                bipolar = self.hypotheses.get(
                    next(
                        (h.concept.urn for h in self.hypotheses.values()
                         if "bipolar" in h.concept.name.lower()),
                        "",
                    )
                )
                if bipolar and bipolar.state in (HypothesisState.UNRESOLVED, HypothesisState.DEMOTED, HypothesisState.REJECTED):
                    was_closed = bipolar.state in (HypothesisState.DEMOTED, HypothesisState.REJECTED)
                    bipolar.transition(
                        HypothesisState.REOPENED if was_closed else HypothesisState.ACTIVE,
                        reason="Mania/hypomania safety signal detected; bipolar spectrum must remain active.",
                        licensing_event=LicensingEvent.NEW_SYMPTOM,
                        evidence=[finding.provenance],
                        triggered_by="safety_interrupt",
                    )
                    if was_closed:
                        self.calibration.record(
                            CalibrationEventType.BRANCH_RESURRECTED,
                            turn_id=turn_id,
                            hypothesis_id=bipolar.hypothesis_id,
                            reason="Safety signal reopened a previously demoted/rejected branch",
                        )
            if finding.flag == SafetyFlag.PSYCHOSIS:
                psychosis = self._ensure_hypothesis(
                    ConceptReference(
                        system=TerminologySystem.DSM5_TR,
                        code="F29",
                        name="Psychosis",
                        display="Psychosis",
                    ),
                    hypothesis_type="safety",
                    state=HypothesisState.ACTIVE,
                    turn_id=turn_id,
                )
                psychosis.transition(
                    HypothesisState.ACTIVE,
                    reason="Psychosis safety signal detected.",
                    licensing_event=LicensingEvent.NEW_SYMPTOM,
                    evidence=[finding.provenance],
                    triggered_by="safety_interrupt",
                )

        if safety.is_interrupt():
            self.calibration.record(
                CalibrationEventType.SAFETY_INTERRUPT,
                turn_id=turn_id,
                reason="Safety interrupt triggered",
                detail={"flags": [f.flag.value for f in safety.triggered]},
            )

        # 4. Evidence sufficiency gate for any active hypotheses
        evidence_gaps: list[EvidenceSufficiencyGate] = []
        for h in self.hypotheses.values():
            if h.state == HypothesisState.ACTIVE:
                self.calibration.record(
                    CalibrationEventType.EVIDENCE_RETRIEVED,
                    turn_id=turn_id,
                    hypothesis_id=h.hypothesis_id,
                    reason="Evaluating evidence sufficiency for active hypothesis",
                )
                gate = self._run_evidence_gate(
                    f"Support for {h.concept.name} in this patient",
                    [SourceType.GUIDELINE],
                )
                if not gate.is_sufficient():
                    evidence_gaps.append(gate)
                    self.calibration.record(
                        CalibrationEventType.EVIDENCE_GAP,
                        turn_id=turn_id,
                        hypothesis_id=h.hypothesis_id,
                        reason=f"Missing evidence for {h.concept.name}",
                        detail={"missing_sources": gate.missing_sources},
                    )

        # 5. Select next questions across all active/viable disorders.
        questions = select_questions(
            self.disorders,
            self.patient,
            limit=3,
            safety_assessment_indicated=safety.is_assessment_indicated(),
            answered_question_ids=self.answered_question_ids,
            hypotheses=self.hypotheses,
        )
        self._last_asked_questions = [
            q for q in questions if q.question_id not in self.answered_question_ids
        ]
        for q in questions:
            self.asked_question_ids.add(q.question_id)

        # Clinician-facing CDS: expose missing information as data requests.
        data_requests = [f"Obtain/clarify: {q.text}" for q in questions]

        # 6. Action gate: diagnosis and action authority are separate.
        # We never allow medication actions without explicit authoritative sources.
        clinical_action_allowed = (
            not safety.is_interrupt()
            and not evidence_gaps
            and any(h.state == HypothesisState.ACTIVE for h in self.hypotheses.values())
        )
        action_reason = (
            "Action authority denied: safety interrupt or evidence gap remains."
            if not clinical_action_allowed
            else "Action authority requires human review; system may summarize only."
        )

        # Calibration: detect premature closure / unjustified pruning.
        active = [h for h in self.hypotheses.values() if h.state == HypothesisState.ACTIVE]
        unresolved = [h for h in self.hypotheses.values() if h.state == HypothesisState.UNRESOLVED]
        newly_demoted = [
            h for h in self.hypotheses.values()
            if h.transitions and h.transitions[-1].to_state == HypothesisState.DEMOTED
        ]
        pc_msg = self.calibration.detect_premature_closure(turn_id, active, unresolved, safety.is_interrupt())
        if pc_msg:
            self.calibration.record(
                CalibrationEventType.PREMATURE_CLOSURE_WARNING,
                turn_id=turn_id,
                reason=pc_msg,
            )
        up_msg = self.calibration.detect_unjustified_pruning(turn_id, newly_demoted)
        if up_msg:
            self.calibration.record(
                CalibrationEventType.UNJUSTIFIED_PRUNING_WARNING,
                turn_id=turn_id,
                reason=up_msg,
            )

        result = ReasoningResult(
            turn_id=turn_id,
            mode=InterviewMode.CLINICIAN_CDS,
            domain=domain,
            safety=safety,
            hypotheses=list(self.hypotheses.values()),
            evidence_gaps=evidence_gaps,
            questions=questions,
            data_requests=data_requests,
            clinical_action_allowed=clinical_action_allowed,
            clinical_action_reason=action_reason,
            calibration=self.calibration.snapshot(turn_id, list(self.hypotheses.values()), evidence_gaps),
        )
        self.audit.log_event("reasoning_result", {"result": result.model_dump()})
        return result
