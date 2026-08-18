"""Deterministic evidence-conflict resolution for contradictory claims.

When multiple authoritative sources disagree about the same clinical proposition,
the resolver applies a fixed policy and records any downgrade/contradiction so
that the reasoning engine never silently picks one source.
"""

from datetime import UTC, datetime
from typing import Any

from ..models.provenance import (
    ClaimStatus,
    Contradiction,
    EvidenceLevel,
    ProvenanceRecord,
)

# Higher score = higher authority.
_EVIDENCE_PRIORITY: dict[EvidenceLevel, int] = {
    EvidenceLevel.REGULATORY: 4,
    EvidenceLevel.GUIDELINE: 3,
    EvidenceLevel.SYNTHESIS: 2,
    EvidenceLevel.TRIAL: 2,
    EvidenceLevel.OBSERVATIONAL: 1,
    EvidenceLevel.EXPERT: 0,
    EvidenceLevel.TERMINOLOGY_ONLY: 0,
    EvidenceLevel.UNKNOWN: -1,
}


def _parse_date(date_value: str | None) -> datetime | None:
    """Best-effort parse ISO-ish dates; return None on failure."""
    if not date_value:
        return None
    for fmt in ("%Y%m%d", "%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(date_value, fmt).replace(tzinfo=UTC)
        except ValueError:
            continue
    return None


def _source_score(rec: ProvenanceRecord) -> tuple[int, datetime, str]:
    """Return a sortable key: (authority, freshness, evidence_span)."""
    priority = _EVIDENCE_PRIORITY.get(rec.evidence_level, 0)
    date = _parse_date(rec.publication_date) or _parse_date(rec.retrieved_at.isoformat() if rec.retrieved_at else None)
    if date is None:
        # Un-dated sources sort behind dated ones.
        date = datetime.min.replace(tzinfo=UTC)
    return (priority, date, rec.evidence_span or "")


def resolve_claims(
    claim_text: str,
    sources: list[ProvenanceRecord],
    context: dict[str, Any] | None = None,
) -> tuple[ProvenanceRecord, list[Contradiction]]:
    """Resolve contradictory claims deterministically.

    Policy:
      1. Prefer the source with the highest evidence_level.
      2. At the same level, prefer the most recent publication/retrieval date.
      3. At the same level/date, prefer the source with a specific evidence_span.
      4. If the winning claim contradicts another source at the same or higher
         level, downgrade the resolved claim to CONTRADICTED and record a
         Contradiction object.
    """
    if not sources:
        raise ValueError("At least one source is required")

    sorted_sources = sorted(sources, key=_source_score, reverse=True)
    winner = sorted_sources[0]

    contradictions: list[Contradiction] = []
    winner_priority = _EVIDENCE_PRIORITY.get(winner.evidence_level, 0)

    for other in sorted_sources[1:]:
        other_priority = _EVIDENCE_PRIORITY.get(other.evidence_level, 0)

        # A contradiction is material if the other source is at the same or
        # higher evidence level as the winner.
        if other_priority >= winner_priority:
            contradictions.append(
                Contradiction(
                    claim_a=winner,
                    claim_b=other,
                    populations=context.get("populations", []) if context else [],
                    resolution_rule="prefer_stronger_or_newer",
                )
            )

    if contradictions:
        resolved = winner.model_copy(update={
            "status": ClaimStatus.CONTRADICTED,
            "confidence": "uncertain",
        })
        return resolved, contradictions

    return winner, []
