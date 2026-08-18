"""SNOMED CT terminology retrieval layer for observations, symptoms, and findings.

Wraps the SQLite database produced by scripts/ingest/snomed_ct.py.
Only the Snapshot terminology files are imported; no clinical claims are made
from the terminology itself.
"""

import sqlite3
from pathlib import Path
from typing import Any

from ..models.provenance import EvidenceLevel, ProvenanceRecord, SourceType
from ..models.terminology import ConceptReference, TerminologySystem


class SnomedCtRetrievalError(Exception):
    """Raised when SNOMED CT retrieval cannot complete."""


class SnomedCtStore:
    """Local SNOMED CT SQLite access."""

    def __init__(self, db_path: Path, release: str = "unknown") -> None:
        self.db_path = Path(db_path).expanduser()
        self.release = release

    def connect(self) -> sqlite3.Connection:
        if not self.db_path.exists():
            raise SnomedCtRetrievalError(
                f"SNOMED CT database not found at {self.db_path}. "
                "Run scripts/ingest/snomed_ct.py first."
            )
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        return con

    # Concept kinds that may represent a patient's clinical state. Restricting to
    # these prevents dangerous matches such as "down" -> "Down syndrome (disorder)"
    # being drawn from unrelated hierarchies (organisms, physical objects, colours).
    CLINICAL_STATE_TAGS = ("finding", "disorder", "situation", "event")

    def search(
        self,
        query: str,
        limit: int = 10,
        semantic_tags: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Return active SNOMED CT description rows matching `query`.

        When `semantic_tags` is provided, only concepts whose FSN semantic tag is
        in that list are returned. Callers normalizing patient observations should
        pass `CLINICAL_STATE_TAGS`; unfiltered search over the full terminology
        produces clinically unsafe matches.
        """
        con = self.connect()
        try:
            sql = """
                SELECT d.id AS description_id, d.conceptId, d.typeId, d.term,
                       d.languageCode, d.active, c.semanticTag
                FROM snomed_description_fts fts
                JOIN snomed_descriptions d ON d.id = fts.descriptionId
                JOIN snomed_concepts c ON c.id = d.conceptId
                WHERE snomed_description_fts MATCH ?
                  AND c.active = 1
            """
            params: list[Any] = [query]
            if semantic_tags:
                placeholders = ",".join("?" * len(semantic_tags))
                sql += f" AND c.semanticTag IN ({placeholders})"
                params.extend(tag.lower() for tag in semantic_tags)
            sql += " ORDER BY rank LIMIT ?"
            params.append(limit)
            return [dict(r) for r in con.execute(sql, params)]
        finally:
            con.close()

    def semantic_tag(self, concept_id: str) -> str | None:
        """Return the FSN semantic tag for a concept, e.g. "disorder"."""
        con = self.connect()
        try:
            row = con.execute(
                "SELECT semanticTag FROM snomed_concepts WHERE id = ?", (concept_id,)
            ).fetchone()
            return row["semanticTag"] if row else None
        finally:
            con.close()

    def by_code(self, concept_id: str) -> dict[str, Any] | None:
        """Return the preferred active English description for a concept."""
        con = self.connect()
        try:
            row = con.execute(
                """
                SELECT id AS description_id, conceptId, typeId, term,
                       languageCode, active
                FROM snomed_descriptions
                WHERE conceptId = ? AND active = 1 AND languageCode = 'en'
                ORDER BY
                    CASE typeId
                        WHEN '900000000000003001' THEN 1
                        WHEN '900000000000013009' THEN 2
                        ELSE 3
                    END
                LIMIT 1
                """,
                (concept_id,),
            ).fetchone()
            return dict(row) if row else None
        finally:
            con.close()

    def is_a(self, concept_id: str, ancestor_id: str) -> bool:
        """Return True if `concept_id` is transitively a subtype of `ancestor_id`.

        This is a simple breadth-first walk over the IS A relationship graph. It
        is intentionally bounded to keep local queries fast.
        """
        con = self.connect()
        try:
            visited: set[str] = set()
            frontier = {concept_id}
            # Bound the traversal depth to avoid runaway queries on large graphs.
            for _ in range(25):
                if not frontier:
                    return False
                if ancestor_id in frontier:
                    return True
                visited.update(frontier)
                placeholders = ",".join("?" * len(frontier))
                sql = f"""
                    SELECT destinationId
                    FROM snomed_relationships
                    WHERE active = 1
                      AND typeId = '116680003'
                      AND sourceId IN ({placeholders})
                """
                next_frontier = {
                    row["destinationId"]
                    for row in con.execute(sql, tuple(frontier))
                    if row["destinationId"] not in visited
                }
                frontier = next_frontier
            return False
        finally:
            con.close()

    def to_concept(self, row: dict[str, Any]) -> ConceptReference:
        """Convert a SNOMED CT description row to a normalized ConceptReference."""
        return ConceptReference(
            system=TerminologySystem.SNOMED_CT,
            code=row["conceptId"],
            name=row["term"],
            display=row["term"],
            version=self.release,
        )

    def provenance_for(self, row: dict[str, Any]) -> ProvenanceRecord:
        return ProvenanceRecord(
            claim=f"SNOMED CT {row['conceptId']}: {row['term']}",
            status="SUPPORTED",
            source_type=SourceType.TERMINOLOGY,
            source_id=f"SNOMED_CT:{row['conceptId']}",
            source_version=self.release,
            evidence_level=EvidenceLevel.TERMINOLOGY_ONLY,
            confidence="established",
        )
