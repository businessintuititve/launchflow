"""LOINC terminology retrieval layer for assessments and clinical observations.

Wraps the SQLite database produced by scripts/ingest/loinc.py.
"""

import sqlite3
from pathlib import Path
from typing import Any

from ..models.assessment import (
    AdministrationType,
    AssessmentInstrument,
    InstrumentPurpose,
)
from ..models.provenance import EvidenceLevel, ProvenanceRecord, SourceType
from ..models.terminology import ConceptReference, TerminologySystem


class LoincRetrievalError(Exception):
    """Raised when LOINC retrieval cannot complete."""


class LoincStore:
    """Local LOINC SQLite access."""

    def __init__(self, db_path: Path, release: str = "unknown") -> None:
        self.db_path = Path(db_path).expanduser()
        self.release = release

    def connect(self) -> sqlite3.Connection:
        if not self.db_path.exists():
            raise LoincRetrievalError(
                f"LOINC database not found at {self.db_path}. "
                "Run scripts/ingest/loinc.py first."
            )
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        return con

    def search(
        self,
        query: str,
        limit: int = 20,
        classes: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Return LOINC rows matching `query` in name or LOINC number."""
        con = self.connect()
        try:
            sql = """
                SELECT loinc_num, component, property, time_aspct, system,
                       scale_typ, method_typ, class, long_common_name, shortname, status
                FROM loinc_codes
                WHERE (
                    long_common_name LIKE ? COLLATE NOCASE
                    OR shortname LIKE ? COLLATE NOCASE
                    OR loinc_num LIKE ?
                )
            """
            params: list[Any] = [f"%{query}%", f"%{query}%", f"%{query}%"]
            if classes:
                placeholders = ",".join("?" * len(classes))
                sql += f" AND class IN ({placeholders})"
                params.extend(classes)
            sql += " ORDER BY class, long_common_name LIMIT ?"
            params.append(limit)
            rows = con.execute(sql, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            con.close()

    def by_code(self, loinc_num: str) -> dict[str, Any] | None:
        con = self.connect()
        try:
            row = con.execute(
                "SELECT * FROM loinc_codes WHERE loinc_num = ?",
                (loinc_num,),
            ).fetchone()
            return dict(row) if row else None
        finally:
            con.close()

    def to_concept(self, row: dict[str, Any]) -> ConceptReference:
        """Convert a LOINC row to a normalized ConceptReference."""
        return ConceptReference(
            system=TerminologySystem.LOINC,
            code=row["loinc_num"],
            name=row["shortname"] or row["long_common_name"],
            display=row["long_common_name"],
            version=self.release,
        )

    def provenance_for(self, row: dict[str, Any]) -> ProvenanceRecord:
        return ProvenanceRecord(
            claim=f"LOINC {row['loinc_num']}: {row['long_common_name']}",
            status="SUPPORTED",
            source_type=SourceType.TERMINOLOGY,
            source_id=f"LOINC:{row['loinc_num']}",
            source_version=self.release,
            evidence_level=EvidenceLevel.TERMINOLOGY_ONLY,
            confidence="established",
        )

    def instrument_from_loinc(self, row: dict[str, Any]) -> AssessmentInstrument:
        """Best-effort mapping from a LOINC row to an AssessmentInstrument.

        LOINC class hints (e.g. SURVEY.MH) are used to set instrument purposes.
        """
        purposes = []
        loinc_class = (row.get("class") or "").upper()
        name = (row.get("long_common_name") or "").lower()

        if "survey" in loinc_class or "panel" in loinc_class:
            purposes.append(InstrumentPurpose.SCREENING)
        if "score" in name or "severity" in name or "total" in name:
            purposes.append(InstrumentPurpose.SEVERITY)
        if "monitor" in name or "follow" in name:
            purposes.append(InstrumentPurpose.MONITORING)
        if not purposes:
            purposes.append(InstrumentPurpose.SCREENING)

        return AssessmentInstrument(
            concept=self.to_concept(row),
            purposes=purposes,
            administration=[AdministrationType.PATIENT_REPORTED, AdministrationType.COMPUTERIZED],
            num_items=None,
            provenance=self.provenance_for(row),
        )
