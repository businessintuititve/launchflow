"""RxNorm medication identity retrieval layer.

Wraps the local SQLite database produced by scripts/rxnorm_import.py.
This module does NOT provide prescribing guidance; it only returns normalized
terminology (identity, form, strength, relationships).
"""

import sqlite3
from pathlib import Path
from typing import Any

from ..models.medication import MedicationIdentity
from ..models.provenance import EvidenceLevel, ProvenanceRecord, SourceType
from ..models.terminology import ConceptReference, TerminologySystem

PREFERRED_TTYS = ("IN", "PIN", "MIN", "SCD", "SBD", "SCDF", "SBDF", "BN", "DF", "DFG")


class RxNormRetrievalError(Exception):
    """Raised when RxNorm retrieval cannot complete."""


class RxNormStore:
    """Local RxNorm SQLite access with provenance wrapping."""

    def __init__(self, db_path: Path, release_version: str = "unknown") -> None:
        self.db_path = Path(db_path).expanduser()
        self.release_version = release_version

    def connect(self) -> sqlite3.Connection:
        if not self.db_path.exists():
            raise RxNormRetrievalError(
                f"RxNorm database not found at {self.db_path}. "
                "Run scripts/rxnorm_import.py first."
            )
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        return con

    def search(self, query: str, limit: int = 8) -> list[dict[str, Any]]:
        """Return matching RxNorm concepts, preferred term types first."""
        con = self.connect()
        try:
            # Exact match first.
            rows = con.execute(
                """
                SELECT RXCUI, STR, TTY, SAB
                FROM rxnconso
                WHERE STR = ? COLLATE NOCASE
                  AND COALESCE(SUPPRESS,'') != 'Y'
                ORDER BY CASE TTY
                    WHEN 'IN' THEN 1 WHEN 'PIN' THEN 2 WHEN 'MIN' THEN 3
                    WHEN 'SCD' THEN 4 WHEN 'SBD' THEN 5 WHEN 'BN' THEN 6
                    ELSE 20 END
                LIMIT ?
                """,
                (query, limit),
            ).fetchall()
            if not rows:
                # FTS if available.
                try:
                    safe = '"' + query.replace('"', '""') + '"'
                    rows = con.execute(
                        """
                        SELECT RXCUI, STR, TTY, SAB
                        FROM rxn_strings_fts
                        WHERE rxn_strings_fts MATCH ?
                        LIMIT ?
                        """,
                        (safe, limit),
                    ).fetchall()
                except sqlite3.OperationalError:
                    pass
            if not rows:
                # Substring fallback.
                rows = con.execute(
                    """
                    SELECT RXCUI, STR, TTY, SAB
                    FROM rxnconso
                    WHERE STR LIKE ? COLLATE NOCASE
                      AND COALESCE(SUPPRESS,'') != 'Y'
                    ORDER BY LENGTH(STR), STR
                    LIMIT ?
                    """,
                    (f"%{query}%", limit),
                ).fetchall()
            return [dict(r) for r in rows]
        finally:
            con.close()

    def concept_names(self, rxcui: str, limit: int = 12) -> list[dict[str, Any]]:
        con = self.connect()
        try:
            return [
                dict(r)
                for r in con.execute(
                    """
                    SELECT STR, TTY, SAB
                    FROM rxnconso
                    WHERE RXCUI = ?
                      AND COALESCE(SUPPRESS,'') != 'Y'
                    ORDER BY CASE TTY
                        WHEN 'IN' THEN 1 WHEN 'PIN' THEN 2 WHEN 'MIN' THEN 3
                        WHEN 'SCD' THEN 4 WHEN 'SBD' THEN 5 WHEN 'BN' THEN 6
                        ELSE 20 END,
                        STR
                    LIMIT ?
                    """,
                    (rxcui, limit),
                ).fetchall()
            ]
        finally:
            con.close()

    def relationships(self, rxcui: str, limit: int = 20) -> list[dict[str, Any]]:
        con = self.connect()
        try:
            return [
                dict(r)
                for r in con.execute(
                    """
                    SELECT RXCUI1, REL, RELA, RXCUI2, SAB
                    FROM rxnrel
                    WHERE (RXCUI1 = ? OR RXCUI2 = ?)
                      AND COALESCE(SUPPRESS,'') != 'Y'
                    LIMIT ?
                    """,
                    (rxcui, rxcui, limit),
                ).fetchall()
            ]
        finally:
            con.close()

    def build_identity(self, query: str) -> MedicationIdentity | None:
        """Return the best ingredient-level identity match for a query, or None."""
        hits = self.search(query, limit=5)
        if not hits:
            return None
        best = hits[0]
        names = self.concept_names(best["RXCUI"])
        ingredient_name = best["STR"]
        for n in names:
            if n["TTY"] in ("IN", "PIN"):
                ingredient_name = n["STR"]
                break

        concept = ConceptReference(
            system=TerminologySystem.RXNORM,
            code=best["RXCUI"],
            name=ingredient_name,
            display=ingredient_name,
            version=self.release_version,
        )
        return MedicationIdentity(
            rxcui=best["RXCUI"],
            name=ingredient_name,
            tty=best["TTY"],
            ingredient=concept,
            provenance=ProvenanceRecord(
                claim=f"{ingredient_name} maps to RxNorm CUI {best['RXCUI']} ({best['TTY']}).",
                status="SUPPORTED",
                source_type=SourceType.TERMINOLOGY,
                source_id=f"RXNORM:{best['RXCUI']}",
                source_version=self.release_version,
                evidence_level=EvidenceLevel.TERMINOLOGY_ONLY,
                confidence="established",
            ),
        )
