"""Deterministic evidence-conflict resolution tests."""

from datetime import UTC, datetime

from gpt_oss_psychiatry.models.provenance import (
    ClaimStatus,
    EvidenceLevel,
    ProvenanceRecord,
    SourceType,
)
from gpt_oss_psychiatry.reasoning.conflict_resolution import resolve_claims


def _record(
    claim: str,
    level: EvidenceLevel,
    date: str,
    span: str = "",
) -> ProvenanceRecord:
    return ProvenanceRecord(
        claim=claim,
        status=ClaimStatus.SUPPORTED,
        source_type=SourceType.FDA_LABEL if level == EvidenceLevel.REGULATORY else SourceType.GUIDELINE,
        source_id="test",
        source_version="1",
        publication_date=date,
        evidence_level=level,
        evidence_span=span,
        retrieved_at=datetime.now(UTC),
    )


def test_no_conflict_returns_winner() -> None:
    sources = [_record("claim A", EvidenceLevel.GUIDELINE, "2024-01-01")]
    winner, conflicts = resolve_claims("test claim", sources)
    assert winner.status == ClaimStatus.SUPPORTED
    assert conflicts == []


def test_regulatory_beats_guideline() -> None:
    sources = [
        _record("guideline says X", EvidenceLevel.GUIDELINE, "2026-01-01"),
        _record("FDA label says not X", EvidenceLevel.REGULATORY, "2020-01-01"),
    ]
    winner, conflicts = resolve_claims("test claim", sources)
    assert winner.claim == "FDA label says not X"
    assert conflicts == []


def test_same_level_newer_wins_and_records_conflict() -> None:
    sources = [
        _record("guideline old says X", EvidenceLevel.GUIDELINE, "2024-01-01", "guideline/v1"),
        _record("guideline new says not X", EvidenceLevel.GUIDELINE, "2026-01-01", "guideline/v2"),
    ]
    winner, conflicts = resolve_claims("test claim", sources)
    assert winner.claim == "guideline new says not X"
    assert winner.status == ClaimStatus.CONTRADICTED
    assert len(conflicts) == 1
    assert conflicts[0].resolution_rule == "prefer_stronger_or_newer"
