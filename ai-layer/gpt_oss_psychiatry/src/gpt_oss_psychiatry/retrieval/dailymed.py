"""DailyMed SPL label retrieval layer.

Wraps a SQLite database produced by scripts/ingest/dailymed_spl.py. Each label
is returned as a MedicationLabel with provenance attached.
"""

import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..models.medication import LabeledDoseInfo, MedicationIdentity, MedicationLabel
from ..models.provenance import ClaimStatus, EvidenceLevel, ProvenanceRecord, SourceType


class DailyMedRetrievalError(Exception):
    """Raised when DailyMed SPL retrieval cannot complete."""


class DailyMedStore:
    """Local DailyMed SPL SQLite access."""

    def __init__(self, db_path: Path, release: str = "unknown") -> None:
        self.db_path = Path(db_path).expanduser()
        self.release = release

    def connect(self) -> sqlite3.Connection:
        if not self.db_path.exists():
            raise DailyMedRetrievalError(
                f"DailyMed SPL database not found at {self.db_path}. "
                "Run scripts/ingest/dailymed_spl.py first."
            )
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        return con

    def labels_for_ingredient(self, ingredient: str) -> list[MedicationLabel]:
        """Return all SPL labels whose active ingredients include `ingredient`."""
        con = self.connect()
        try:
            rows = con.execute(
                """
                SELECT l.set_id, l.version_number, l.effective_time, l.product_name,
                       l.title, l.source_path
                FROM spl_labels l
                JOIN spl_ingredients i ON i.set_id = l.set_id
                WHERE i.ingredient_name LIKE ?
                ORDER BY l.effective_time DESC
                """,
                (f"%{ingredient.lower()}%",),
            ).fetchall()

            labels: list[MedicationLabel] = []
            for row in rows:
                set_id = row["set_id"]
                version = row["version_number"] or "1"
                effective = row["effective_time"] or ""
                product = row["product_name"] or row["title"] or ""

                identity = MedicationIdentity(
                    rxcui="",
                    name=ingredient.lower(),
                    tty="IN",
                    provenance=ProvenanceRecord(
                        claim=f"{product} (DailyMed setId {set_id})",
                        status=ClaimStatus.SUPPORTED,
                        source_type=SourceType.FDA_LABEL,
                        source_id=f"DailyMed:{set_id}",
                        source_version=version,
                        publication_date=effective,
                        evidence_level=EvidenceLevel.REGULATORY,
                        confidence="established",
                    ),
                )

                sections = con.execute(
                    """
                    SELECT section_key, loinc_code, title, text
                    FROM spl_sections
                    WHERE set_id = ?
                    """,
                    (set_id,),
                ).fetchall()

                label = MedicationLabel(
                    identity=identity,
                    label_version=version,
                    label_date=effective,
                    provenance=identity.provenance,
                )
                for sec in sections:
                    prov = ProvenanceRecord(
                        claim=f"{sec['title']}: {sec['text'][:200]}",
                        status=ClaimStatus.SUPPORTED,
                        source_type=SourceType.FDA_LABEL,
                        source_id=f"DailyMed:{set_id}",
                        source_version=version,
                        publication_date=effective,
                        evidence_span=f"DailyMed:{set_id}:section:{sec['loinc_code']}:{sec['section_key']}",
                        evidence_level=EvidenceLevel.REGULATORY,
                        confidence="established",
                        retrieved_at=datetime.now(UTC),
                    )
                    _attach_section(label, sec["section_key"], prov)

                # Best-effort dosing stub from the dosage_administration section.
                dosing_section = next(
                    (s for s in sections if s["section_key"] == "dosage_administration"), None
                )
                if dosing_section:
                    label.dosing.append(
                        LabeledDoseInfo(
                            population="adults",
                            administration_notes=dosing_section["text"][:2000],
                            provenance=ProvenanceRecord(
                                claim=f"Labeled dosing for {product}",
                                status=ClaimStatus.SUPPORTED,
                                source_type=SourceType.FDA_LABEL,
                                source_id=f"DailyMed:{set_id}",
                                source_version=version,
                                publication_date=effective,
                                evidence_span=f"DailyMed:{set_id}:section:34068-7:dosage_administration",
                                evidence_level=EvidenceLevel.REGULATORY,
                                confidence="established",
                            ),
                        )
                    )

                labels.append(label)
            return labels
        finally:
            con.close()


def _attach_section(label: MedicationLabel, key: str, provenance: ProvenanceRecord) -> None:
    """Map a section key to the right MedicationLabel list."""
    mapping: dict[str, Any] = {
        "boxed_warnings": label.boxed_warnings,
        "indications_usage": label.indications,
        "dosage_administration": label.dosing,
        "contraindications": label.contraindications,
        "warnings_precautions": label.warnings_precautions,
        "adverse_reactions": label.adverse_reactions,
        "drug_interactions": label.drug_interactions,
        "use_specific_populations": label.use_in_specific_populations,
        "overdosage": label.overdose,
        "description": label.pharmacology_text,
        "pharmacokinetics": label.pharmacokinetics_text,
    }
    if key == "indications_usage":
        # Indications require structured objects, handled separately.
        return
    if key in mapping:
        mapping[key].append(provenance)
