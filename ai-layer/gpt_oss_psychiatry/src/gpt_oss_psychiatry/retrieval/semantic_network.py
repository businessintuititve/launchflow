"""UMLS Semantic Network metadata retrieval.

This module does NOT provide SNOMED CT clinical concepts. It only exposes
semantic types and relationships from the downloaded `sn_current.tar` for
terminology metadata and sanity-checking.
"""

import sqlite3
from pathlib import Path
from typing import Any


class SemanticNetworkRetrievalError(Exception):
    """Raised when semantic-network retrieval cannot complete."""


class SemanticNetworkStore:
    """Local UMLS Semantic Network SQLite access."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path).expanduser()

    def connect(self) -> sqlite3.Connection:
        if not self.db_path.exists():
            raise SemanticNetworkRetrievalError(
                f"Semantic Network database not found at {self.db_path}. "
                "Run scripts/ingest/umls_semantic_network.py first."
            )
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        return con

    def get_type(self, sty: str) -> dict[str, Any] | None:
        con = self.connect()
        try:
            row = con.execute(
                "SELECT * FROM semnet_types WHERE sty = ? COLLATE NOCASE",
                (sty,),
            ).fetchone()
            return dict(row) if row else None
        finally:
            con.close()

    def relations(self, source_sty: str | None = None) -> list[dict[str, Any]]:
        con = self.connect()
        try:
            if source_sty:
                rows = con.execute(
                    "SELECT * FROM semnet_relations WHERE source_sty = ? COLLATE NOCASE",
                    (source_sty,),
                ).fetchall()
            else:
                rows = con.execute("SELECT * FROM semnet_relations").fetchall()
            return [dict(r) for r in rows]
        finally:
            con.close()
