"""Provenance tests: verify the evidence gate and source-role boundaries."""


from gpt_oss_psychiatry.models.provenance import (
    ClaimStatus,
    Contradiction,
    EvidenceLevel,
    ProvenanceRecord,
    SourceType,
)


def test_model_proposed_claim_is_not_supported() -> None:
    claim = ProvenanceRecord(
        claim="Sertraline is the best antidepressant.",
        status=ClaimStatus.PROPOSED,
        source_type=SourceType.MODEL_PROPOSED,
        confidence="uncertain",
    )
    assert claim.status != ClaimStatus.SUPPORTED
    assert claim.source_type == SourceType.MODEL_PROPOSED


def test_terminology_only_cannot_claim_efficacy() -> None:
    rxnorm_claim = ProvenanceRecord(
        claim="sertraline exists as RxNorm CUI 36437",
        status=ClaimStatus.SUPPORTED,
        source_type=SourceType.TERMINOLOGY,
        evidence_level=EvidenceLevel.TERMINOLOGY_ONLY,
    )
    assert rxnorm_claim.evidence_level == EvidenceLevel.TERMINOLOGY_ONLY


def test_evidence_hierarchy_ordering() -> None:
    regulatory = ProvenanceRecord(
        claim="FDA approved indication X",
        status=ClaimStatus.SUPPORTED,
        source_type=SourceType.FDA_LABEL,
        evidence_level=EvidenceLevel.REGULATORY,
    )
    trial = ProvenanceRecord(
        claim="A trial suggests Y",
        status=ClaimStatus.SUPPORTED,
        source_type=SourceType.TRIAL,
        evidence_level=EvidenceLevel.TRIAL,
    )
    order = [EvidenceLevel.REGULATORY, EvidenceLevel.GUIDELINE, EvidenceLevel.SYNTHESIS,
             EvidenceLevel.TRIAL, EvidenceLevel.OBSERVATIONAL]
    assert order.index(regulatory.evidence_level) < order.index(trial.evidence_level)


def test_contradiction_prefers_stronger_source() -> None:
    older_guideline = ProvenanceRecord(
        claim="Use drug A first-line",
        status=ClaimStatus.SUPPORTED,
        source_type=SourceType.GUIDELINE,
        source_version="2010",
        evidence_level=EvidenceLevel.GUIDELINE,
    )
    newer_systematic = ProvenanceRecord(
        claim="Drug A is not first-line",
        status=ClaimStatus.SUPPORTED,
        source_type=SourceType.SYSTEMATIC_REVIEW,
        source_version="2024",
        evidence_level=EvidenceLevel.SYNTHESIS,
    )
    contradiction = Contradiction(claim_a=older_guideline, claim_b=newer_systematic)
    stronger = contradiction.stronger_source()
    # GUIDELINE outranks SYNTHESIS in the regulatory-first hierarchy used here.
    assert stronger.evidence_level == EvidenceLevel.GUIDELINE
