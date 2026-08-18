"""Drugs@FDA regulatory provenance retrieval layer.

Wraps the SQLite database produced by scripts/ingest/drugsatfda.py. Provides
application, submission, marketing-status, therapeutic-equivalence, and
application-document retrieval for medications/active ingredients.
"""

import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..models.provenance import ClaimStatus, EvidenceLevel, ProvenanceRecord, SourceType


class DrugsAtFdaRetrievalError(Exception):
    """Raised when Drugs@FDA retrieval cannot complete."""


class DrugsAtFdaStore:
    """Local Drugs@FDA SQLite access."""

    def __init__(self, db_path: Path, release: str = "unknown") -> None:
        self.db_path = Path(db_path).expanduser()
        self.release = release

    def connect(self) -> sqlite3.Connection:
        if not self.db_path.exists():
            raise DrugsAtFdaRetrievalError(
                f"Drugs@FDA database not found at {self.db_path}. "
                "Run scripts/ingest/drugsatfda.py first."
            )
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        return con

    def products_for_ingredient(
        self,
        ingredient: str,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Return FDA product records matching the active ingredient."""
        con = self.connect()
        try:
            rows = con.execute(
                """
                SELECT p.*, a.appl_type, a.sponsor_name
                FROM fda_products p
                JOIN fda_applications a ON a.appl_no = p.appl_no
                WHERE p.active_ingredient LIKE ?
                ORDER BY p.appl_no, p.product_no
                LIMIT ?
                """,
                (f"%{ingredient.upper()}%", limit),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            con.close()

    def submission_history(self, appl_no: str) -> list[dict[str, Any]]:
        """Return submission history for an application number."""
        con = self.connect()
        try:
            rows = con.execute(
                """
                SELECT submission_type, submission_no, submission_status,
                       submission_status_date, review_priority, submissions_public_notes
                FROM fda_submissions
                WHERE appl_no = ?
                ORDER BY submission_status_date DESC
                """,
                (appl_no,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            con.close()

    def marketing_status(self, appl_no: str, product_no: str) -> dict[str, Any] | None:
        con = self.connect()
        try:
            row = con.execute(
                """
                SELECT ms.marketing_status_id, msl.MarketingStatusDescription
                FROM fda_marketing_status ms
                JOIN MarketingStatus_Lookup msl ON msl.MarketingStatusID = ms.marketing_status_id
                WHERE ms.appl_no = ? AND ms.product_no = ?
                """,
                (appl_no, product_no),
            ).fetchone()
            return dict(row) if row else None
        finally:
            con.close()

    def application_docs(self, appl_no: str, limit: int = 20) -> list[dict[str, Any]]:
        con = self.connect()
        try:
            rows = con.execute(
                """
                SELECT application_docs_type_id, application_docs_title,
                       application_docs_url, application_docs_date
                FROM fda_application_docs
                WHERE appl_no = ?
                ORDER BY application_docs_date DESC
                LIMIT ?
                """,
                (appl_no, limit),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            con.close()

    def provenance_for_product(self, product: dict[str, Any]) -> ProvenanceRecord:
        claim = (
            f"FDA {product.get('appl_type', 'application')} {product['appl_no']} "
            f"product {product['product_no']}: {product.get('drug_name', '')} "
            f"({product.get('active_ingredient', '')}) {product.get('strength', '')} "
            f"{product.get('form', '')}"
        ).strip()
        return ProvenanceRecord(
            claim=claim,
            status=ClaimStatus.SUPPORTED,
            source_type=SourceType.FDA_LABEL,
            source_id=f"Drugs@FDA:{product['appl_no']}",
            source_version=self.release,
            evidence_span=f"Products:{product['appl_no']}:{product['product_no']}",
            evidence_level=EvidenceLevel.REGULATORY,
            confidence="established",
            retrieved_at=datetime.now(UTC),
        )
