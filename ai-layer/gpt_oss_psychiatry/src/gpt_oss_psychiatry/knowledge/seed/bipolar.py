"""Canonical seed for Bipolar and Related Disorders (DSM-5-TR F31.x).

This is deliberately conservative: it seeds the criteria and differentials needed
to keep an MDD-focused reasoning engine from prematurely closing on unipolar
depression when mania/hypomania signals appear.
"""

from datetime import UTC, datetime

from ...models.disorder import (
    DiagnosticCriterion,
    DifferentialBranch,
    DiscriminatingFeature,
    DisorderRecord,
    DisorderSpecifier,
    MedicalRuleOut,
)
from ...models.provenance import EvidenceLevel, ProvenanceRecord, SourceType
from ...models.terminology import ConceptReference, TerminologySystem

BIPOLAR_CONCEPT = ConceptReference(
    system=TerminologySystem.DSM5_TR,
    code="F31.x",
    name="Bipolar and Related Disorders",
    display="Bipolar and Related Disorders",
)


def _prov(claim: str) -> ProvenanceRecord:
    return ProvenanceRecord(
        claim=claim,
        status="SUPPORTED",
        source_type=SourceType.GUIDELINE,
        source_id="DSM-5-TR",
        source_version="DSM-5-TR",
        evidence_level=EvidenceLevel.GUIDELINE,
        evidence_span="Bipolar and Related Disorders criteria",
        publication_date="2022",
        retrieved_at=datetime.now(UTC),
        confidence="established",
    )


def build_bipolar_record() -> DisorderRecord:
    return DisorderRecord(
        concept=BIPOLAR_CONCEPT,
        name="Bipolar and Related Disorders",
        aliases=["bipolar disorder", "bipolar", "bipolar I", "bipolar II"],
        diagnostic_criteria=[
            DiagnosticCriterion(
                code="F31-A1",
                criterion_type="CORE",
                text="Manic episode: distinct period of abnormally and persistently elevated, expansive, or irritable mood and abnormally and persistently increased goal-directed activity or energy.",
                required=True,
                minimum_count=1,
                duration_days=7,
                provenance=_prov("DSM-5-TR manic episode A: mood/activity change"),
            ),
            DiagnosticCriterion(
                code="F31-A2",
                criterion_type="ASSOCIATED",
                text="During the mood disturbance, three (or four if mood is only irritable) of: inflated self-esteem/grandiosity, decreased need for sleep, more talkative than usual, flight of ideas/racing thoughts, distractibility, increase in goal-directed activity or psychomotor agitation, excessive involvement in risky activities.",
                required=False,
                minimum_count=3,
                provenance=_prov("DSM-5-TR manic episode B: associated symptoms"),
            ),
            DiagnosticCriterion(
                code="F31-A3",
                criterion_type="FUNCTIONAL",
                text="The mood disturbance is sufficiently severe to cause marked impairment in social or occupational functioning or to necessitate hospitalization, or there are psychotic features.",
                required=False,
                provenance=_prov("DSM-5-TR manic episode severity/impairment"),
            ),
            DiagnosticCriterion(
                code="F31-H1",
                criterion_type="CORE",
                text="Hypomanic episode: distinct period of abnormally and persistently elevated, expansive, or irritable mood and abnormally and persistently increased activity or energy, lasting at least 4 consecutive days.",
                required=True,
                minimum_count=1,
                duration_days=4,
                provenance=_prov("DSM-5-TR hypomanic episode A"),
            ),
            DiagnosticCriterion(
                code="F31-MDE",
                criterion_type="CORE",
                text="Major depressive episode may also occur and is defined by the same criteria as Major Depressive Disorder.",
                required=False,
                provenance=_prov("DSM-5-TR bipolar MDE overlap with MDD criteria"),
            ),
        ],
        required_duration_days=4,
        inclusion_criteria=[
            "History of mania, hypomania, or mixed features is the defining distinction from unipolar depression.",
            "Current depressive symptoms do not rule out bipolar disorder if past manic/hypomanic episodes have occurred.",
        ],
        exclusion_criteria=[
            "Symptoms are not attributable to physiological effects of a substance or another medical condition.",
        ],
        specifiers=[
            DisorderSpecifier(
                code="F31.1-4",
                name="Severity/psychosis specifier",
                description="Mild/moderate/severe, with or without psychotic features.",
                provenance=_prov("DSM-5-TR bipolar severity specifiers"),
            ),
            DisorderSpecifier(
                code="F31.x/PF",
                name="With peripartum onset",
                description="Onset during pregnancy or within 4 weeks postpartum.",
                provenance=_prov("DSM-5-TR bipolar peripartum specifier"),
            ),
        ],
        differential_diagnoses=[
            DifferentialBranch(
                disorder=ConceptReference(
                    system=TerminologySystem.DSM5_TR,
                    code="F32.x/F33.x",
                    name="Major Depressive Disorder",
                    display="Major Depressive Disorder",
                ),
                overlap_summary="Both can present with depressive episodes; MDD requires absence of lifetime mania/hypomania.",
                discriminating_features=[
                    DiscriminatingFeature(
                        feature="lifetime history of mania or hypomania",
                        direction="closes",
                        target_disorder=BIPOLAR_CONCEPT,
                        rationale="If a patient has ever had a manic/hypomanic episode, MDD alone is not the correct diagnosis.",
                        provenance=_prov("Bipolar vs MDD discriminating feature"),
                    ),
                ],
                priority=1,
                provenance=_prov("Bipolar-MDD differential"),
            ),
            DifferentialBranch(
                disorder=ConceptReference(
                    system=TerminologySystem.DSM5_TR,
                    code="F25.x",
                    name="Schizoaffective Disorder",
                    display="Schizoaffective Disorder",
                ),
                overlap_summary="Mood symptoms plus psychosis; schizoaffective requires psychosis without mood symptoms for 2+ weeks.",
                discriminating_features=[
                    DiscriminatingFeature(
                        feature="psychotic symptoms present outside of mood episodes",
                        direction="raises",
                        target_disorder=ConceptReference(
                            system=TerminologySystem.DSM5_TR,
                            code="F25.x",
                            name="Schizoaffective Disorder",
                            display="Schizoaffective Disorder",
                        ),
                        rationale="Prominent psychosis outside mood episodes favors schizoaffective over bipolar.",
                        provenance=_prov("Bipolar vs schizoaffective discriminating feature"),
                    ),
                ],
                priority=3,
                provenance=_prov("Bipolar-schizoaffective differential"),
            ),
        ],
        common_mimics=[
            MedicalRuleOut(
                condition=ConceptReference(
                    system=TerminologySystem.DSM5_TR,
                    code="F15.x/F19.x",
                    name="Substance/medication-induced mania",
                    display="Substance/medication-induced mania",
                ),
                discriminating_features=["Temporal relationship to stimulants, antidepressants, corticosteroids, or other substances."],
                recommended_workup=["Toxicology", "medication history"],
                provenance=_prov("Substance-induced mania rule-out"),
            ),
            MedicalRuleOut(
                condition=ConceptReference(
                    system=TerminologySystem.DSM5_TR,
                    code="F60.3",
                    name="Borderline personality disorder",
                    display="Borderline personality disorder",
                ),
                discriminating_features=["Affective instability is reactive and brief, not sustained 4-7 day episodes."],
                recommended_workup=["Longitudinal history"],
                provenance=_prov("BPD vs bipolar rule-out"),
            ),
        ],
        epidemiology=[],
        assessment_instruments=[],
        provenance=_prov("DSM-5-TR Bipolar and Related Disorders"),
    )
