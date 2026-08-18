"""Canonical seed data for Major Depressive Disorder (MDD).

This module constructs a structured DisorderRecord from DSM-5-TR and
authoritative assessment literature. It is intentionally conservative:
epidemiologic claims are tagged as such, and no treatment recommendations are
included here.
"""

from ...models.assessment import (
    AdministrationType,
    AssessmentInstrument,
    InstrumentPurpose,
    ScoreInterpretation,
)
from ...models.disorder import (
    DiagnosticCriterion,
    DifferentialBranch,
    DisorderRecord,
    DisorderSpecifier,
    EpidemiologicFact,
)
from ...models.provenance import EvidenceLevel, ProvenanceRecord, SourceType
from ...models.terminology import ConceptReference, TerminologySystem

DSM5_TR = ProvenanceRecord(
    claim="Diagnostic criteria for Major Depressive Episode / Major Depressive Disorder",
    status="SUPPORTED",
    source_type=SourceType.GUIDELINE,
    source_id="DSM-5-TR",
    source_version="2022",
    evidence_span="pp. 177-188",
    evidence_level=EvidenceLevel.GUIDELINE,
    jurisdiction="APA",
    confidence="established",
)

MDD_CONCEPT = ConceptReference(
    system=TerminologySystem.DSM5_TR,
    code="F32.x/F33.x",
    name="Major Depressive Disorder",
    display="Major Depressive Disorder",
    version="DSM-5-TR 2022",
    aliases=["MDD", "major depression", "unipolar depression"],
)


def _criterion(code: str, text: str, criterion_type: str, required: bool = False,
               minimum_count: int | None = None, duration_days: int | None = None) -> DiagnosticCriterion:
    return DiagnosticCriterion(
        code=code,
        criterion_type=criterion_type,
        text=text,
        required=required,
        minimum_count=minimum_count,
        duration_days=duration_days,
        provenance=DSM5_TR,
    )


def build_mdd_record() -> DisorderRecord:
    criteria = [
        _criterion(
            "MDD-A",
            "Five (or more) of the following symptoms have been present during the same 2-week period "
            "and represent a change from previous functioning; at least one of the symptoms is either "
            "(1) depressed mood or (2) loss of interest or pleasure.",
            "REQUIRED",
            required=True,
            minimum_count=5,
        ),
        _criterion("MDD-1", "Depressed mood most of the day, nearly every day.", "CORE"),
        _criterion("MDD-2", "Markedly diminished interest or pleasure in all, or almost all, activities.", "CORE"),
        _criterion("MDD-3", "Significant weight change or change in appetite nearly every day.", "ASSOCIATED"),
        _criterion("MDD-4", "Insomnia or hypersomnia nearly every day.", "ASSOCIATED"),
        _criterion("MDD-5", "Psychomotor agitation or retardation nearly every day.", "ASSOCIATED"),
        _criterion("MDD-6", "Fatigue or loss of energy nearly every day.", "ASSOCIATED"),
        _criterion("MDD-7", "Feelings of worthlessness or excessive/inappropriate guilt.", "ASSOCIATED"),
        _criterion("MDD-8", "Diminished ability to think or concentrate, or indecisiveness.", "ASSOCIATED"),
        _criterion("MDD-9", "Recurrent thoughts of death, suicidal ideation, or suicide attempt.", "ASSOCIATED"),
        _criterion(
            "MDD-B",
            "The symptoms cause clinically significant distress or impairment in social, occupational, "
            "or other important areas of functioning.",
            "FUNCTIONAL",
            required=True,
        ),
        _criterion(
            "MDD-C",
            "The episode is not attributable to the physiological effects of a substance or another "
            "medical condition.",
            "EXCLUSION",
            required=True,
        ),
        _criterion(
            "MDD-D",
            "The occurrence of the major depressive episode is not better explained by schizoaffective "
            "disorder, schizophrenia, schizophreniform disorder, delusional disorder, or other specified "
            "or unspecified schizophrenia spectrum and other psychotic disorder.",
            "EXCLUSION",
            required=True,
        ),
        _criterion(
            "MDD-DUR",
            "Symptoms have been present during the same 2-week period.",
            "DURATION",
            required=True,
            duration_days=14,
        ),
    ]

    specifiers = [
        DisorderSpecifier(
            code="MDD-SPEC-1",
            name="With anxious distress",
            description="Presence of at least two symptoms of tension/restlessness, worry, difficulty concentrating, "
                        "fear that something awful will happen, or feeling unable to control worry.",
            provenance=DSM5_TR,
        ),
        DisorderSpecifier(
            code="MDD-SPEC-2",
            name="With melancholic features",
            description="Loss of pleasure in almost all activities and lack of reactivity; at least three of: "
                        "distinct quality of depressed mood, early morning awakening, psychomotor changes, "
                        "anorexia/weight loss, excessive guilt.",
            provenance=DSM5_TR,
        ),
        DisorderSpecifier(
            code="MDD-SPEC-3",
            name="With atypical features",
            description="Mood reactivity, weight gain/appetite increase, hypersomnia, leaden paralysis, "
                        "interpersonal rejection sensitivity.",
            provenance=DSM5_TR,
        ),
        DisorderSpecifier(
            code="MDD-SPEC-4",
            name="With psychotic features",
            description="Delusions or hallucinations; mood-congruent or mood-incongruent.",
            provenance=DSM5_TR,
        ),
    ]

    severity = [
        _criterion(
            "MDD-SEV-MILD",
            "Mild: Few, if any, symptoms in excess of those required for diagnosis; symptoms result in only "
            "minor functional impairment.",
            "SEVERITY",
        ),
        _criterion(
            "MDD-SEV-MOD",
            "Moderate: Symptoms or functional impairment between mild and severe.",
            "SEVERITY",
        ),
        _criterion(
            "MDD-SEV-SEV",
            "Severe: Several symptoms in excess of those required for diagnosis; symptoms markedly interfere "
            "with occupational/social functioning.",
            "SEVERITY",
        ),
    ]

    differentials = [
        DifferentialBranch(
            disorder=ConceptReference(
                system=TerminologySystem.DSM5_TR,
                code="F31.x",
                name="Bipolar and Related Disorders",
                display="Bipolar depression / Bipolar I or II",
            ),
            overlap_summary="Depressed mood, fatigue, sleep disturbance, psychomotor changes.",
            priority=1,
            provenance=DSM5_TR,
        ),
        DifferentialBranch(
            disorder=ConceptReference(
                system=TerminologySystem.ICD10CM,
                code="F43.21",
                name="Adjustment Disorder with Depressed Mood",
                display="Adjustment disorder with depressed mood",
            ),
            overlap_summary="Low mood following an identifiable stressor; fewer than 5 MDD symptoms.",
            priority=2,
            provenance=DSM5_TR,
        ),
        DifferentialBranch(
            disorder=ConceptReference(
                system=TerminologySystem.ICD10CM,
                code="F34.1",
                name="Persistent Depressive Disorder (Dysthymia)",
                display="Persistent depressive disorder",
            ),
            overlap_summary="Chronic depressed mood with fewer symptoms and longer duration criterion (2 years).",
            priority=3,
            provenance=DSM5_TR,
        ),
        DifferentialBranch(
            disorder=ConceptReference(
                system=TerminologySystem.DSM5_TR,
                code="F84.2",
                name="Attention-Deficit/Hyperactivity Disorder",
                display="ADHD",
            ),
            overlap_summary="Concentration difficulties, psychomotor agitation, low frustration tolerance; "
                          "onset in childhood and context-dependent.",
            priority=4,
            provenance=DSM5_TR,
        ),
    ]

    # Medical mimics (hypothyroidism, anemia, sleep apnea) should be added as
    # MedicalRuleOut records once authoritative workup details are seeded.

    epidemiology = [
        EpidemiologicFact(
            category="prevalence",
            claim="Major depressive disorder is one of the most common psychiatric disorders worldwide.",
            population="general",
            provenance=ProvenanceRecord(
                claim="Major depressive disorder is one of the most common psychiatric disorders worldwide.",
                status="SUPPORTED",
                source_type=SourceType.GUIDELINE,
                source_id="DSM-5-TR",
                source_version="2022",
                evidence_level=EvidenceLevel.GUIDELINE,
                patient_applicability="general",
                confidence="established",
            ),
        ),
    ]

    phq9 = AssessmentInstrument(
        concept=ConceptReference(
            system=TerminologySystem.LOINC,
            code="44261-6",
            name="Patient Health Questionnaire 9 item (PHQ-9)",
            display="PHQ-9",
        ),
        purposes=[InstrumentPurpose.SCREENING, InstrumentPurpose.SEVERITY, InstrumentPurpose.MONITORING],
        administration=[AdministrationType.PATIENT_REPORTED, AdministrationType.COMPUTERIZED],
        target_conditions=[MDD_CONCEPT],
        num_items=9,
        score_range=(0, 27),
        interpretations=[
            ScoreInterpretation(label="Minimal", min_score=0, max_score=4, description="Minimal symptoms"),
            ScoreInterpretation(
                label="Mild", min_score=5, max_score=9, description="Mild depression", is_diagnostic_threshold=False
            ),
            ScoreInterpretation(label="Moderate", min_score=10, max_score=14, description="Moderate depression"),
            ScoreInterpretation(
                label="Moderately severe", min_score=15, max_score=19, description="Moderately severe depression"
            ),
            ScoreInterpretation(label="Severe", min_score=20, max_score=27, description="Severe depression"),
        ],
        cannot_be_used_for=["Formal DSM-5-TR diagnosis without independent clinical assessment"],
        provenance=ProvenanceRecord(
            claim="PHQ-9 is a 9-item self-report measure for depression screening and severity monitoring.",
            status="SUPPORTED",
            source_type=SourceType.PRIMARY_LITERATURE,
            source_id="Kroenke et al. 2001 JGIM",
            evidence_level=EvidenceLevel.OBSERVATIONAL,
            confidence="established",
        ),
    )

    return DisorderRecord(
        concept=MDD_CONCEPT,
        name="Major Depressive Disorder",
        aliases=["MDD", "major depression", "major depressive disorder"],
        diagnostic_criteria=criteria,
        required_duration_days=14,
        exclusion_criteria=[
            "Not attributable to substance or another medical condition",
            "Not better explained by schizophrenia spectrum/psychotic disorder",
        ],
        specifiers=specifiers,
        severity_criteria=severity,
        differential_diagnoses=differentials,
        epidemiology=epidemiology,
        assessment_instruments=[phq9],
        provenance=DSM5_TR,
        version="DSM-5-TR 2022",
    )
