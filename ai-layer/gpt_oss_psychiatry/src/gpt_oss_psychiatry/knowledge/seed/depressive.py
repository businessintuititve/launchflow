"""Depressive disorders seed (DSM-5-TR).

Populates the canonical registry with the full depressive spectrum beyond
Major Depressive Disorder. Each record is checked against the registry
validator before registration.
"""

from ...models.assessment import (
    AdministrationType,
    AssessmentInstrument,
    InstrumentPurpose,
)
from ...models.disorder import (
    CriterionType,
    DiagnosticCriterion,
    DifferentialBranch,
    DiscriminatingFeature,
    DisorderCategory,
    DisorderRecord,
    DisorderSpecifier,
    EpidemiologicFact,
    MedicalRuleOut,
    SafetyConsideration,
    TreatmentEvidence,
)
from ...models.provenance import EvidenceLevel, ProvenanceRecord, SourceType
from ...models.terminology import ConceptReference, TerminologySystem

DSM5_TR = ProvenanceRecord(
    claim="DSM-5-TR diagnostic criteria",
    status="SUPPORTED",
    source_type=SourceType.GUIDELINE,
    source_name="DSM-5-TR",
    evidence_level=EvidenceLevel.GUIDELINE,
    confidence="established",
)


_CODE_SYSTEM = TerminologySystem.DSM5_TR


def _concept(code: str, name: str, display: str | None = None) -> ConceptReference:
    return ConceptReference(
        system=_CODE_SYSTEM,
        code=code,
        name=name,
        display=display or name,
    )


def _criterion(
    code: str,
    text: str,
    criterion_type: CriterionType,
    *,
    required: bool = False,
    minimum_count: int | None = None,
    duration_days: int | None = None,
) -> DiagnosticCriterion:
    return DiagnosticCriterion(
        code=code,
        criterion_type=criterion_type,
        text=text,
        required=required,
        minimum_count=minimum_count,
        duration_days=duration_days,
        provenance=DSM5_TR,
    )


def _discriminates(feature: str, target: ConceptReference, direction: str, rationale: str) -> DiscriminatingFeature:
    return DiscriminatingFeature(
        feature=feature,
        direction=direction,
        target_disorder=target,
        rationale=rationale,
        provenance=DSM5_TR,
    )


def _differential(
    code: str,
    name: str,
    overlap: str,
    priority: int,
    features: list[DiscriminatingFeature],
) -> DifferentialBranch:
    return DifferentialBranch(
        disorder=_concept(code, name),
        overlap_summary=overlap,
        discriminating_features=features,
        priority=priority,
        provenance=DSM5_TR,
    )


def _mimic(
    system: TerminologySystem,
    code: str,
    name: str,
    features: list[str],
    workup: list[str],
) -> MedicalRuleOut:
    return MedicalRuleOut(
        condition=ConceptReference(
            system=system,
            code=code,
            name=name,
            display=name,
        ),
        discriminating_features=features,
        recommended_workup=workup,
        provenance=DSM5_TR,
    )


def _safety(flag: str, description: str) -> SafetyConsideration:
    return SafetyConsideration(flag=flag, description=description, provenance=DSM5_TR)


def _treatment(claim: str, indication: str = "") -> TreatmentEvidence:
    return TreatmentEvidence(
        intervention=claim,
        indication=indication,
        evidence_level="GUIDELINE",
        provenance=DSM5_TR,
    )


def _assessment(
    code: str,
    name: str,
    purposes: list[InstrumentPurpose],
    cannot: list[str],
) -> AssessmentInstrument:
    return AssessmentInstrument(
        concept=ConceptReference(
            system=TerminologySystem.LOINC,
            code=code,
            name=name,
            display=name,
        ),
        purposes=purposes,
        administration=[AdministrationType.PATIENT_REPORTED, AdministrationType.CLINICIAN_ADMINISTERED],
        target_conditions=[_concept("F32.x/F33.x", "Major Depressive Disorder")],
        cannot_be_used_for=cannot,
        provenance=DSM5_TR,
    )


def _epi(category: str, claim: str) -> EpidemiologicFact:
    return EpidemiologicFact(category=category, claim=claim, provenance=DSM5_TR)


# ---------------------------------------------------------------------------
# Persistent Depressive Disorder (Dysthymia)
# ---------------------------------------------------------------------------


PDD_CONCEPT = _concept("F34.1", "Persistent Depressive Disorder (Dysthymia)")


def build_persistent_depressive_disorder_record() -> DisorderRecord:
    return DisorderRecord(
        concept=PDD_CONCEPT,
        name=PDD_CONCEPT.name,
        category=DisorderCategory.DEPRESSIVE,
        aliases=["dysthymia", "chronic depression", "PDD"],
        diagnostic_criteria=[
            _criterion(
                "A",
                "Depressed mood for most of the day, for more days than not, for at least 2 years (1 year in children/adolescents).",
                CriterionType.CORE,
                required=True,
            ),
            _criterion(
                "B",
                "While depressed, two or more of: poor appetite or overeating, insomnia or hypersomnia, low energy/fatigue, low self-esteem, poor concentration/decision-making, feelings of hopelessness.",
                CriterionType.ASSOCIATED,
                required=True,
                minimum_count=2,
            ),
            _criterion(
                "C",
                "During the 2-year period, never without symptoms A and B for more than 2 months at a time.",
                CriterionType.DURATION,
                required=True,
            ),
            _criterion(
                "D",
                "Criteria for a major depressive episode may be continuously present for 2 years.",
                CriterionType.ASSOCIATED,
            ),
            _criterion(
                "E",
                "No manic episode, no hypomanic episode, and no cyclothymic disorder.",
                CriterionType.EXCLUSION,
                required=True,
            ),
            _criterion(
                "F",
                "Not attributable to physiological effects of a substance or another medical condition.",
                CriterionType.EXCLUSION,
                required=True,
            ),
            _criterion(
                "G",
                "Symptoms cause clinically significant distress or impairment.",
                CriterionType.FUNCTIONAL,
                required=True,
            ),
        ],
        required_duration_days=730,
        inclusion_criteria=[
            "Chronic depressed mood most days, not meeting full MDD episode criteria continuously.",
        ],
        exclusion_criteria=[
            "Not better explained by a persistent major depressive episode without chronic dysthymic symptoms.",
            "No history of mania or hypomania.",
            "Not substance/medication-induced or due to another medical condition.",
        ],
        specifiers=[
            DisorderSpecifier(
                code="early-onset",
                name="Early Onset",
                description="Onset before age 21 years.",
                provenance=DSM5_TR,
            ),
            DisorderSpecifier(
                code="late-onset",
                name="Late Onset",
                description="Onset at age 21 years or older.",
                provenance=DSM5_TR,
            ),
            DisorderSpecifier(
                code="with-pure-dysthymic-syndrome",
                name="With Pure Dysthymic Syndrome",
                description="No full major depressive episodes during the prior 2 years.",
                provenance=DSM5_TR,
            ),
            DisorderSpecifier(
                code="with-persistent-major-depressive-episode",
                name="With Persistent Major Depressive Episode",
                description="Full MDD criteria met throughout the prior 2-year period.",
                provenance=DSM5_TR,
            ),
        ],
        severity_criteria=[
            _criterion("mild", "Few symptoms beyond those required; only minor functional impairment.", CriterionType.SEVERITY),
            _criterion("moderate", "Symptoms and impairment between mild and severe.", CriterionType.SEVERITY),
            _criterion("severe", "Many symptoms beyond those required; marked functional interference.", CriterionType.SEVERITY),
        ],
        differential_diagnoses=[
            _differential(
                "F32.x/F33.x",
                "Major Depressive Disorder",
                "Both involve depressed mood and neurovegetative symptoms.",
                priority=1,
                features=[
                    _discriminates(
                        "Chronicity >=2 years in adults",
                        _concept("F32.x/F33.x", "Major Depressive Disorder"),
                        "raises",
                        "PDD requires chronic symptoms; MDD episodes are typically shorter and more acute.",
                    ),
                    _discriminates(
                        "Lower severity, persistent course",
                        _concept("F32.x/F33.x", "Major Depressive Disorder"),
                        "raises",
                        "PDD symptoms are less severe but more enduring than typical MDD episodes.",
                    ),
                ],
            ),
            _differential(
                "F34.0",
                "Cyclothymic Disorder",
                "Chronic mood disturbance.",
                priority=3,
                features=[
                    _discriminates(
                        "Hypomanic periods",
                        _concept("F34.0", "Cyclothymic Disorder"),
                        "raises",
                        "Cyclothymia includes hypomanic symptoms; PDD does not.",
                    ),
                ],
            ),
        ],
        common_mimics=[
            _mimic(
                TerminologySystem.ICD10CM,
                "E03.9",
                "Hypothyroidism",
                ["Fatigue, low mood, weight gain, cold intolerance."],
                ["TSH", "free T4"],
            ),
            _mimic(
                TerminologySystem.ICD10CM,
                "G47.33",
                "Obstructive Sleep Apnea",
                ["Non-restorative sleep, daytime somnolence, snoring, fatigue."],
                ["Sleep study"],
            ),
        ],
        epidemiology=[
            _epi("prevalence", "Lifetime prevalence approximately 2.5% in the United States."),
        ],
        natural_history=[
            _epi("course", "Chronic course with relapses and remissions; early onset predicts longer illness duration."),
        ],
        functional_impact=[
            _epi("impairment", "Persistent impairment in social, occupational, and role functioning."),
        ],
        risk_factors=[
            _epi("risk_factor", "Family history of mood disorders, early adversity, neuroticism."),
        ],
        developmental_considerations=[
            _epi("development", "In children/adolescents, duration criterion is 1 year and mood may be irritable rather than depressed."),
        ],
        comorbidities=[
            _epi("comorbidity", "Frequently comorbid with anxiety, substance use, and personality disorders."),
        ],
        safety_considerations=[
            _safety(
                "SUICIDALITY",
                "Chronic depression carries persistent suicide risk; assess ideation, plan, intent, and means.",
            ),
        ],
        treatment_evidence=[
            # Specific medication claims are intentionally linked to the general medication repository.
            _treatment(
                "Evidence-based psychotherapies (CBT, IPT) and antidepressant pharmacotherapy are first-line for PDD.",
                indication="Persistent Depressive Disorder",
            ),
        ],
        medication_evidence=[],
        assessment_instruments=[
            _assessment(
                "44249-1",
                "PHQ-9",
                [InstrumentPurpose.SCREENING, InstrumentPurpose.SEVERITY],
                ["Formal DSM-5-TR diagnosis without independent clinical assessment"],
            ),
        ],
        provenance=DSM5_TR,
        version="DSM-5-TR",
        last_reviewed="2022-03",
    )


# ---------------------------------------------------------------------------
# Disruptive Mood Dysregulation Disorder
# ---------------------------------------------------------------------------


DMDD_CONCEPT = _concept("F34.81", "Disruptive Mood Dysregulation Disorder")


def build_disruptive_mood_dysregulation_disorder_record() -> DisorderRecord:
    return DisorderRecord(
        concept=DMDD_CONCEPT,
        name=DMDD_CONCEPT.name,
        category=DisorderCategory.DEPRESSIVE,
        aliases=["DMDD"],
        diagnostic_criteria=[
            _criterion(
                "A",
                "Severe recurrent temper outbursts manifested verbally or behaviorally that are grossly out of proportion in intensity or duration to the situation.",
                CriterionType.CORE,
                required=True,
            ),
            _criterion(
                "B",
                "The temper outbursts are inconsistent with developmental level.",
                CriterionType.CORE,
                required=True,
            ),
            _criterion(
                "C",
                "Temper outbursts occur, on average, 3 or more times per week.",
                CriterionType.DURATION,
                required=True,
            ),
            _criterion(
                "D",
                "Mood between outbursts is persistently irritable or angry most of the day, nearly every day, observable by others.",
                CriterionType.CORE,
                required=True,
            ),
            _criterion(
                "E",
                "Criteria present for 12 or more months; no period of 3 or more consecutive months with all symptoms absent.",
                CriterionType.DURATION,
                required=True,
            ),
            _criterion(
                "F",
                "Criteria present in at least two of three settings (home, school, peers) and severe in at least one.",
                CriterionType.FUNCTIONAL,
                required=True,
            ),
            _criterion(
                "G",
                "Age of onset before 10 years.",
                CriterionType.DURATION,
                required=True,
            ),
            _criterion(
                "H",
                "Never met full criteria for mania or hypomania concurrently for more than 1 day.",
                CriterionType.EXCLUSION,
                required=True,
            ),
            _criterion(
                "I",
                "Not during a major depressive episode and not better explained by another mental disorder.",
                CriterionType.EXCLUSION,
                required=True,
            ),
        ],
        required_duration_days=365,
        inclusion_criteria=[
            "Severe, recurrent temper outbursts with chronic irritable/angry mood in children.",
        ],
        exclusion_criteria=[
            "Onset must be before age 10 years.",
            "No concurrent manic or hypomanic episodes.",
            "Not attributable to substance, medical condition, or another mental disorder.",
        ],
        specifiers=[
            DisorderSpecifier(
                code="mild",
                name="Mild",
                description="Symptoms in one setting only.",
                provenance=DSM5_TR,
            ),
            DisorderSpecifier(
                code="moderate-severe",
                name="Moderate to Severe",
                description="Symptoms in two or more settings.",
                provenance=DSM5_TR,
            ),
        ],
        differential_diagnoses=[
            _differential(
                "F31.x",
                "Bipolar and Related Disorders",
                "Both can present with severe irritability and behavioral dyscontrol.",
                priority=1,
                features=[
                    _discriminates(
                        "No distinct manic/hypomanic episodes",
                        _concept("F31.x", "Bipolar and Related Disorders"),
                        "raises",
                        "DMDD lacks distinct periods of elevated/expansive mood, grandiosity, decreased need for sleep, and goal-directed activity.",
                    ),
                ],
            ),
            _differential(
                "F84.0",
                "Autism Spectrum Disorder",
                "Both can include irritability and emotional dysregulation.",
                priority=2,
                features=[
                    _discriminates(
                        "Core social-communication deficits and restricted/repetitive behaviors",
                        _concept("F84.0", "Autism Spectrum Disorder"),
                        "raises",
                        "ASD requires social-communication impairment and restricted/repetitive behaviors; DMDD is primarily mood/behavioral dysregulation.",
                    ),
                ],
            ),
            _differential(
                "F90.2",
                "Attention-Deficit/Hyperactivity Disorder",
                "Both include irritability and impulsivity.",
                priority=3,
                features=[
                    _discriminates(
                        "Chronic pervasive angry/irritable mood between outbursts",
                        _concept("F90.2", "Attention-Deficit/Hyperactivity Disorder"),
                        "raises",
                        "ADHD may include irritability but not the persistent angry mood between outbursts required for DMDD.",
                    ),
                ],
            ),
        ],
        common_mimics=[
            _mimic(
                TerminologySystem.ICD10CM,
                "F90.2",
                "Attention-Deficit/Hyperactivity Disorder",
                ["ADHD may include irritability but not chronic pervasive angry mood."],
                ["Clinical interview", "ADHD rating scales"],
            ),
            _mimic(
                TerminologySystem.ICD10CM,
                "F43.24",
                "Adjustment Disorder",
                ["Irritability in response to identifiable stressor within 3 months."],
                ["Psychosocial history"],
            ),
        ],
        epidemiology=[
            _epi("prevalence", "Estimated prevalence 2-5% of children/adolescents; more common in males."),
        ],
        natural_history=[
            _epi("course", "High risk of later depressive and/or anxiety disorders, not bipolar disorder."),
        ],
        functional_impact=[
            _epi("impairment", "Marked family, school, and peer impairment; high rates of disciplinary action."),
        ],
        risk_factors=[
            _epi("risk_factor", "Family history of mood, anxiety, and behavioral disorders."),
        ],
        developmental_considerations=[
            _epi("development", "Diagnosis should not be made for the first time before age 6 or after age 18."),
        ],
        comorbidities=[
            _epi("comorbidity", "Frequently comorbid with ADHD, anxiety disorders, and depressive disorders."),
        ],
        safety_considerations=[
            _safety(
                "AGGRESSION_RISK",
                "Severe behavioral outbursts may include aggression toward self or others; assess safety planning.",
            ),
        ],
        treatment_evidence=[
            _treatment(
                "Psychosocial interventions (parent training, dialectical behavior therapy skills) are first-line; pharmacotherapy targets comorbid conditions and irritability.",
                indication="Disruptive Mood Dysregulation Disorder",
            ),
        ],
        medication_evidence=[],
        assessment_instruments=[
            AssessmentInstrument(
                concept=ConceptReference(
                    system=TerminologySystem.LOINC,
                    code="69709-7",
                    name="Affective Reactivity Index",
                    display="Affective Reactivity Index",
                ),
                purposes=[InstrumentPurpose.SCREENING, InstrumentPurpose.MONITORING],
                administration=[AdministrationType.PATIENT_REPORTED, AdministrationType.INFORMANT_REPORTED],
                cannot_be_used_for=["Formal DSM-5-TR diagnosis without independent clinical assessment"],
                provenance=DSM5_TR,
            ),
        ],
        provenance=DSM5_TR,
        version="DSM-5-TR",
        last_reviewed="2022-03",
    )


# ---------------------------------------------------------------------------
# Premenstrual Dysphoric Disorder
# ---------------------------------------------------------------------------


PMDD_CONCEPT = _concept("N94.3", "Premenstrual Dysphoric Disorder")


def build_premenstrual_dysphoric_disorder_record() -> DisorderRecord:
    return DisorderRecord(
        concept=PMDD_CONCEPT,
        name=PMDD_CONCEPT.name,
        category=DisorderCategory.DEPRESSIVE,
        aliases=["PMDD", "late luteal phase dysphoric disorder"],
        diagnostic_criteria=[
            _criterion(
                "A",
                "In the majority of menstrual cycles, at least 5 symptoms present in the final week before menses, improve within a few days after onset, and become minimal/absent in the week post-menses.",
                CriterionType.DURATION,
                required=True,
            ),
            _criterion(
                "A1",
                "One or more of: marked affective lability; marked irritability/anger/interpersonal conflict; marked depressed mood/hopelessness/despair; marked anxiety/tension/feeling keyed up.",
                CriterionType.CORE,
                required=True,
                minimum_count=1,
            ),
            _criterion(
                "A2",
                "One or more of: decreased interest in usual activities; difficulty concentrating; lethargy/fatigue/lack of energy; marked change in appetite/overeating/food cravings; sleep disturbance; feeling overwhelmed/loss of control; physical symptoms (bloating, breast tenderness, weight gain, aches).",
                CriterionType.ASSOCIATED,
                minimum_count=1,
            ),
            _criterion(
                "B",
                "Symptoms associated with clinically significant distress or interference with work, school, social activities, or relationships.",
                CriterionType.FUNCTIONAL,
                required=True,
            ),
            _criterion(
                "C",
                "Symptoms are not merely an exacerbation of another disorder.",
                CriterionType.EXCLUSION,
                required=True,
            ),
            _criterion(
                "D",
                "Criteria confirmed by prospective daily ratings during at least two symptomatic cycles.",
                CriterionType.DURATION,
                required=True,
            ),
        ],
        required_duration_days=60,
        inclusion_criteria=[
            "Cyclic mood, behavioral, and physical symptoms in the luteal phase with remission after menses.",
        ],
        exclusion_criteria=[
            "Prospective daily ratings for at least two symptomatic cycles required.",
            "Not an exacerbation of another mental or medical disorder.",
            "Not attributable to medication or substance use.",
        ],
        specifiers=[
            DisorderSpecifier(
                code="with-peripartum-onset",
                name="With Peripartum Onset",
                description="Onset during pregnancy or in the 4 weeks postpartum, if applicable.",
                provenance=DSM5_TR,
            ),
        ],
        differential_diagnoses=[
            _differential(
                "F32.x/F33.x",
                "Major Depressive Disorder",
                "Both involve depressed mood and functional impairment.",
                priority=1,
                features=[
                    _discriminates(
                        "Symptoms limited to luteal phase and remit after menses",
                        _concept("F32.x/F33.x", "Major Depressive Disorder"),
                        "raises",
                        "MDD symptoms are not tightly tied to menstrual cycle phase.",
                    ),
                ],
            ),
            _differential(
                "F41.1",
                "Generalized Anxiety Disorder",
                "Both include anxiety and tension.",
                priority=2,
                features=[
                    _discriminates(
                        "Cyclic symptom pattern tied to menses",
                        _concept("F41.1", "Generalized Anxiety Disorder"),
                        "raises",
                        "PMDD improves after menses; GAD is persistent and not phase-locked.",
                    ),
                ],
            ),
        ],
        common_mimics=[
            _mimic(
                TerminologySystem.ICD10CM,
                "E28.2",
                "Polycystic Ovary Syndrome",
                ["Hormonal dysregulation can cause mood changes; PMDD is tied to menstrual cycle."],
                ["Menstrual diary", "hormonal evaluation if indicated"],
            ),
            _mimic(
                TerminologySystem.ICD10CM,
                "E01.0",
                "Thyroid dysfunction",
                ["Hypothyroidism can cause depressive symptoms; may worsen premenstrually."],
                ["TSH", "free T4"],
            ),
        ],
        epidemiology=[
            _epi("prevalence", "Affects approximately 1.8-5.8% of women in their reproductive years."),
        ],
        natural_history=[
            _epi("course", "Symptoms recur in most menstrual cycles; severity may worsen with reproductive events."),
        ],
        functional_impact=[
            _epi("impairment", "Significant occupational, academic, and interpersonal impairment during symptomatic days."),
        ],
        risk_factors=[
            _epi("risk_factor", "Prior history of mood or anxiety disorders increases risk."),
        ],
        developmental_considerations=[
            _epi("development", "Diagnosis requires ovulatory cycles; not diagnosed before menarche."),
        ],
        comorbidities=[
            _epi("comorbidity", "High comorbidity with MDD, anxiety disorders, and irritability disorders."),
        ],
        safety_considerations=[
            _safety(
                "SUICIDALITY",
                "Severe dysphoria and hopelessness in the luteal phase can include suicidal ideation; assess during symptomatic window.",
            ),
        ],
        treatment_evidence=[
            _treatment(
                "SSRIs, hormonal interventions (COCs, GnRH agonists, danazol), and cognitive-behavioral therapy are evidence-based treatments.",
                indication="Premenstrual Dysphoric Disorder",
            ),
        ],
        medication_evidence=[],
        assessment_instruments=[
            AssessmentInstrument(
                concept=ConceptReference(
                    system=TerminologySystem.LOINC,
                    code="44249-1",
                    name="PHQ-9",
                    display="PHQ-9",
                ),
                purposes=[InstrumentPurpose.SCREENING, InstrumentPurpose.SEVERITY],
                administration=[AdministrationType.PATIENT_REPORTED],
                target_conditions=[PMDD_CONCEPT],
                cannot_be_used_for=["Establishing menstrual-cycle temporal relationship without prospective diary"],
                provenance=DSM5_TR,
            ),
        ],
        provenance=DSM5_TR,
        version="DSM-5-TR",
        last_reviewed="2022-03",
    )


# ---------------------------------------------------------------------------
# Substance/Medication-Induced Depressive Disorder
# ---------------------------------------------------------------------------


SMIDD_CONCEPT = _concept("F19.94", "Substance/Medication-Induced Depressive Disorder")


def build_substance_medication_induced_depressive_disorder_record() -> DisorderRecord:
    return DisorderRecord(
        concept=SMIDD_CONCEPT,
        name=SMIDD_CONCEPT.name,
        category=DisorderCategory.DEPRESSIVE,
        aliases=["substance-induced depression", "medication-induced depression"],
        diagnostic_criteria=[
            _criterion(
                "A",
                "Prominent and persistent depressed mood or markedly diminished interest/pleasure predominates.",
                CriterionType.CORE,
                required=True,
            ),
            _criterion(
                "B",
                "Evidence from history, physical exam, or lab findings that symptoms developed during or within 1 month of substance intoxication/withdrawal or after exposure to a medication.",
                CriterionType.DURATION,
                required=True,
            ),
            _criterion(
                "C",
                "The involved substance/medication is capable of producing the depressive symptoms.",
                CriterionType.REQUIRED,
                required=True,
            ),
            _criterion(
                "D",
                "Not better explained by a depressive disorder not attributable to substance/medication.",
                CriterionType.EXCLUSION,
                required=True,
            ),
            _criterion(
                "E",
                "Not attributable to delirium.",
                CriterionType.EXCLUSION,
                required=True,
            ),
            _criterion(
                "F",
                "Causes clinically significant distress or impairment.",
                CriterionType.FUNCTIONAL,
                required=True,
            ),
        ],
        required_duration_days=30,
        inclusion_criteria=[
            "Depressive symptoms temporally related to substance use/intoxication/withdrawal or medication initiation/adjustment.",
        ],
        exclusion_criteria=[
            "Not better explained by independent major depressive disorder.",
            "Not attributable to delirium.",
            "Requires evidence of causal substance/medication.",
        ],
        specifiers=[
            DisorderSpecifier(
                code="with-onset-during-intoxication",
                name="With Onset During Intoxication",
                description="Symptoms develop during substance intoxication.",
                provenance=DSM5_TR,
            ),
            DisorderSpecifier(
                code="with-onset-during-withdrawal",
                name="With Onset During Withdrawal",
                description="Symptoms develop during or shortly after substance withdrawal.",
                provenance=DSM5_TR,
            ),
            DisorderSpecifier(
                code="with-onset-after-medication-use",
                name="With Onset After Medication Use",
                description="Symptoms develop after starting or adjusting a medication.",
                provenance=DSM5_TR,
            ),
        ],
        differential_diagnoses=[
            _differential(
                "F32.x/F33.x",
                "Major Depressive Disorder",
                "Same symptom profile; timing and exposure distinguish them.",
                priority=1,
                features=[
                    _discriminates(
                        "Temporal relationship to substance/medication exposure",
                        _concept("F32.x/F33.x", "Major Depressive Disorder"),
                        "raises",
                        "Independent MDD persists outside periods of intoxication/withdrawal/medication exposure.",
                    ),
                ],
            ),
        ],
        common_mimics=[
            _mimic(
                TerminologySystem.ICD10CM,
                "F10.24",
                "Alcohol-induced depressive disorder",
                ["Alcohol intoxication or withdrawal temporally related to mood symptoms."],
                ["CBC", "CMP", "thiamine", "vitamin B12", "TSH"],
            ),
            _mimic(
                TerminologySystem.ICD10CM,
                "T39.1X5A",
                "Corticosteroid-induced mood symptoms",
                ["Prednisone/corticosteroids can precipitate depressive or manic symptoms."],
                ["Medication history", "cortisol workup if indicated"],
            ),
        ],
        epidemiology=[
            _epi("prevalence", "Prevalence varies by substance; common with alcohol, stimulant withdrawal, and corticosteroids."),
        ],
        natural_history=[
            _epi("course", "Symptoms often resolve with substance discontinuation or medication adjustment when causal."),
        ],
        functional_impact=[
            _epi("impairment", "Impairment mirrors that of primary depressive episodes during symptomatic periods."),
        ],
        risk_factors=[
            _epi("risk_factor", "History of substance use disorder, chronic pain treated with opioids, high-dose corticosteroids."),
        ],
        developmental_considerations=[
            _epi("development", "Adolescents and older adults may be more vulnerable to medication-induced mood effects."),
        ],
        comorbidities=[
            _epi("comorbidity", "Commonly comorbid with substance use disorders and anxiety disorders."),
        ],
        safety_considerations=[
            _safety(
                "SUICIDALITY",
                "Depression during intoxication/withdrawal can include acute suicidal ideation; assess and stabilize.",
            ),
            _safety(
                "WITHDRAWAL_RISK",
                "Alcohol/benzodiazepine withdrawal can be life-threatening; do not advise abrupt discontinuation without medical supervision.",
            ),
        ],
        treatment_evidence=[
            _treatment(
                "Treat underlying substance use disorder; address withdrawal; re-evaluate after washout. Medication-induced cases may require dose reduction or switching.",
                indication="Substance/Medication-Induced Depressive Disorder",
            ),
        ],
        medication_evidence=[],
        assessment_instruments=[
            _assessment(
                "44249-1",
                "PHQ-9",
                [InstrumentPurpose.SCREENING, InstrumentPurpose.SEVERITY],
                ["Establishing substance etiology without history/labs"],
            ),
        ],
        provenance=DSM5_TR,
        version="DSM-5-TR",
        last_reviewed="2022-03",
    )


# ---------------------------------------------------------------------------
# Depressive Disorder Due to Another Medical Condition
# ---------------------------------------------------------------------------


DDAMC_CONCEPT = _concept("F06.31", "Depressive Disorder Due to Another Medical Condition")


def build_depressive_disorder_due_to_another_medical_condition_record() -> DisorderRecord:
    return DisorderRecord(
        concept=DDAMC_CONCEPT,
        name=DDAMC_CONCEPT.name,
        category=DisorderCategory.DEPRESSIVE,
        aliases=["medical depressive disorder", "organic depression"],
        diagnostic_criteria=[
            _criterion(
                "A",
                "Prominent and persistent depressed mood or markedly diminished interest/pleasure predominates.",
                CriterionType.CORE,
                required=True,
            ),
            _criterion(
                "B",
                "Evidence from history, physical exam, or lab findings that the disturbance is the direct pathophysiological consequence of another medical condition.",
                CriterionType.REQUIRED,
                required=True,
            ),
            _criterion(
                "C",
                "Not better explained by a depressive disorder not attributable to another medical condition.",
                CriterionType.EXCLUSION,
                required=True,
            ),
            _criterion(
                "D",
                "Not attributable to delirium.",
                CriterionType.EXCLUSION,
                required=True,
            ),
            _criterion(
                "E",
                "Causes clinically significant distress or impairment.",
                CriterionType.FUNCTIONAL,
                required=True,
            ),
        ],
        required_duration_days=None,
        inclusion_criteria=[
            "Depressive symptoms are a direct physiological consequence of a medical condition.",
        ],
        exclusion_criteria=[
            "Not better explained by independent major depressive disorder.",
            "Not attributable to delirium.",
            "Requires evidence of causal medical condition.",
        ],
        specifiers=[
            DisorderSpecifier(
                code="with-depressive-features",
                name="With Depressive Features",
                description="Full criteria for major depression are not met.",
                provenance=DSM5_TR,
            ),
            DisorderSpecifier(
                code="with-major-depressive-like-episode",
                name="With Major Depressive-Like Episode",
                description="Full criteria for major depression are met but attributable to a medical condition.",
                provenance=DSM5_TR,
            ),
        ],
        differential_diagnoses=[
            _differential(
                "F32.x/F33.x",
                "Major Depressive Disorder",
                "Same symptom profile; medical etiology distinguishes them.",
                priority=1,
                features=[
                    _discriminates(
                        "Concurrent documented medical condition known to cause depression",
                        _concept("F32.x/F33.x", "Major Depressive Disorder"),
                        "raises",
                        "Treating the medical condition may resolve or improve mood symptoms.",
                    ),
                ],
            ),
        ],
        common_mimics=[
            _mimic(
                TerminologySystem.ICD10CM,
                "E03.9",
                "Hypothyroidism",
                ["Fatigue, depression, weight gain, cold intolerance; elevated TSH."],
                ["TSH", "free T4"],
            ),
            _mimic(
                TerminologySystem.ICD10CM,
                "E53.8",
                "Vitamin B12 Deficiency",
                ["Depression, cognitive changes, neuropathy; low B12."],
                ["Vitamin B12 level", "CBC", "MMA if borderline"],
            ),
            _mimic(
                TerminologySystem.ICD10CM,
                "G30",
                "Alzheimer Disease",
                ["Depression can be an early feature; assess cognition."],
                ["Cognitive screening", "neuroimaging if indicated"],
            ),
            _mimic(
                TerminologySystem.ICD10CM,
                "G47.33",
                "Obstructive Sleep Apnea",
                ["Non-restorative sleep, daytime somnolence, snoring, fatigue."],
                ["Sleep study"],
            ),
        ],
        epidemiology=[
            _epi("prevalence", "Common in neurological, endocrine, infectious, and autoimmune conditions."),
        ],
        natural_history=[
            _epi("course", "Varies with underlying medical condition; may improve with treatment of causative condition."),
        ],
        functional_impact=[
            _epi("impairment", "Additive impairment from both the medical condition and mood symptoms."),
        ],
        risk_factors=[
            _epi("risk_factor", "Chronic medical illness, especially neurologic, endocrine, and cardiovascular disease."),
        ],
        developmental_considerations=[
            _epi("development", "Older adults and those with neurological conditions are at higher risk."),
        ],
        comorbidities=[
            _epi("comorbidity", "Often co-occurs with anxiety and cognitive disorders in medical populations."),
        ],
        safety_considerations=[
            _safety(
                "SUICIDALITY",
                "Medical illness can compound suicide risk; assess ideation, plan, intent.",
            ),
        ],
        treatment_evidence=[
            _treatment(
                "Treat the underlying medical condition; antidepressants and psychotherapy may be adjunctive when indicated.",
                indication="Depressive Disorder Due to Another Medical Condition",
            ),
        ],
        medication_evidence=[],
        assessment_instruments=[
            _assessment(
                "44249-1",
                "PHQ-9",
                [InstrumentPurpose.SCREENING, InstrumentPurpose.SEVERITY],
                ["Establishing medical etiology without workup"],
            ),
        ],
        provenance=DSM5_TR,
        version="DSM-5-TR",
        last_reviewed="2022-03",
    )
