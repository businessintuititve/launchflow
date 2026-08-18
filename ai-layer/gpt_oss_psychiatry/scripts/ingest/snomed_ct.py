#!/usr/bin/env python3
"""
Import SNOMED CT RF2 Snapshot files into a local SQLite database.

Works directly from either:
  1) the SNOMED CT release ZIP file, or
  2) an already-unzipped SNOMED CT Snapshot folder.

Usage examples:
  python3 snomed_ct.py ~/Downloads/SnomedCT_ManagedServiceUS_PRODUCTION_US1000124_20260301T120000Z.zip
  python3 snomed_ct.py ~/Downloads/SnomedCT_ManagedServiceUS_PRODUCTION_US1000124_20260301T120000Z

Optional output:
  python3 snomed_ct.py SOURCE --db ~/.local/share/gpt-oss-psychiatry/snomedct.db
"""

import argparse
import csv
import sqlite3
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

# SNOMED CT TextDefinition files can contain very long strings.
csv.field_size_limit(2_000_000)

DDL = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;
PRAGMA temp_store=MEMORY;

DROP TABLE IF EXISTS snomed_descriptions;
DROP TABLE IF EXISTS snomed_concepts;
DROP TABLE IF EXISTS snomed_relationships;
DROP TABLE IF EXISTS snomed_text_definitions;
DROP TABLE IF EXISTS snomed_description_fts;

CREATE TABLE snomed_concepts (
    id TEXT PRIMARY KEY,
    effectiveTime TEXT,
    active INTEGER NOT NULL,
    moduleId TEXT,
    definitionStatusId TEXT,
    -- Semantic tag parsed from the Fully Specified Name, e.g. "disorder",
    -- "finding", "procedure". Used to constrain matching to clinically
    -- appropriate concept kinds.
    semanticTag TEXT
);

CREATE TABLE snomed_descriptions (
    id TEXT PRIMARY KEY,
    effectiveTime TEXT,
    active INTEGER NOT NULL,
    moduleId TEXT,
    conceptId TEXT NOT NULL,
    languageCode TEXT,
    typeId TEXT NOT NULL,
    term TEXT NOT NULL,
    caseSignificanceId TEXT,
    FOREIGN KEY (conceptId) REFERENCES snomed_concepts(id)
);

CREATE INDEX idx_desc_concept ON snomed_descriptions(conceptId);
CREATE INDEX idx_desc_active ON snomed_descriptions(active);
CREATE INDEX idx_desc_type ON snomed_descriptions(typeId);

CREATE VIRTUAL TABLE snomed_description_fts USING fts5(
    term,
    conceptId UNINDEXED,
    descriptionId UNINDEXED,
    tokenize='porter unicode61'
);

CREATE TABLE snomed_relationships (
    id TEXT PRIMARY KEY,
    effectiveTime TEXT,
    active INTEGER NOT NULL,
    moduleId TEXT,
    sourceId TEXT NOT NULL,
    destinationId TEXT NOT NULL,
    relationshipGroup INTEGER,
    typeId TEXT NOT NULL,
    characteristicTypeId TEXT,
    modifierId TEXT
);

CREATE INDEX idx_rel_source ON snomed_relationships(sourceId);
CREATE INDEX idx_rel_dest ON snomed_relationships(destinationId);
CREATE INDEX idx_rel_type ON snomed_relationships(typeId);

CREATE TABLE snomed_text_definitions (
    id TEXT PRIMARY KEY,
    effectiveTime TEXT,
    active INTEGER NOT NULL,
    moduleId TEXT,
    conceptId TEXT NOT NULL,
    languageCode TEXT,
    typeId TEXT,
    term TEXT NOT NULL,
    caseSignificanceId TEXT,
    FOREIGN KEY (conceptId) REFERENCES snomed_concepts(id)
);

CREATE INDEX idx_def_concept ON snomed_text_definitions(conceptId);
"""

# SNOMED CT description type IDs
FSN_TYPE_ID = "900000000000003001"
SYNONYM_TYPE_ID = "900000000000013009"
# SNOMED CT relationship type IDs
ISA_RELATIONSHIP_ID = "116680003"


def parse_semantic_tag(fsn: str) -> str | None:
    """Return the lowercased semantic tag from a Fully Specified Name.

    "Major depressive disorder (disorder)" -> "disorder"
    Returns None when the FSN has no trailing parenthesized tag.
    """
    fsn = fsn.rstrip()
    if not fsn.endswith(")"):
        return None
    open_idx = fsn.rfind("(")
    if open_idx == -1:
        return None
    return fsn[open_idx + 1 : -1].strip().lower() or None


def find_snapshot_files(base: Path) -> dict[str, Path]:
    """Locate the Snapshot terminology files under a SNOMED CT release directory."""
    files: dict[str, Path] = {}
    for p in base.rglob("sct2_*_Snapshot*.txt"):
        name = p.name.lower()
        # Match the canonical Snapshot file name segments to avoid conflating
        # Concept, Description, Relationship, and TextDefinition files.
        if "_concept_" in name:
            files["concept"] = p
        elif "_description_" in name and "textdefinition" not in name:
            files["description"] = p
        elif "_relationship_" in name and "statedrelationship" not in name:
            files["relationship"] = p
        elif "_textdefinition_" in name:
            files["text_definition"] = p
    return files


def _open_source(source: Path) -> tuple[Path, tempfile.TemporaryDirectory[Any] | None]:
    """Return the path to the extracted Snapshot directory and an optional temp dir."""
    if source.is_dir():
        return source, None
    if zipfile.is_zipfile(source):
        tmp = tempfile.TemporaryDirectory(prefix="snomedct_")
        print(f"Extracting {source} ...", file=sys.stderr)
        with zipfile.ZipFile(source) as zf:
            zf.extractall(tmp.name)
        return Path(tmp.name), tmp
    raise ValueError(f"Source must be a directory or zip file: {source}")


def _load_table(
    conn: sqlite3.Connection,
    path: Path,
    table: str,
    columns: list[str],
    transform_row: dict[str, Any] | None = None,
) -> int:
    """Bulk-load a tab-delimited RF2 file into the given table."""
    transform_row = transform_row or {}
    if not path.exists():
        print(f"  skipping {table}: file not found at {path}", file=sys.stderr)
        return 0
    print(f"  loading {table} from {path.name} ...", file=sys.stderr)
    count = 0
    placeholders = ",".join("?" * len(columns))
    sql = f"INSERT INTO {table} ({','.join(columns)}) VALUES ({placeholders})"
    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        batch: list[tuple[Any, ...]] = []
        for row in reader:
            values: list[Any] = []
            for col in columns:
                val = row.get(col, "")
                if col in transform_row:
                    val = transform_row[col](val)
                values.append(val)
            batch.append(tuple(values))
            if len(batch) >= 50_000:
                conn.executemany(sql, batch)
                count += len(batch)
                batch.clear()
        if batch:
            conn.executemany(sql, batch)
            count += len(batch)
    return count


def build_db(snapshot_dir: Path, db_path: Path) -> None:
    """Build the SQLite database from SNOMED CT Snapshot files."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    conn.executescript(DDL)

    files = find_snapshot_files(snapshot_dir)
    required = {"concept", "description", "relationship"}
    missing = required - set(files.keys())
    if missing:
        raise FileNotFoundError(f"Missing required Snapshot files: {missing}")

    _load_table(
        conn,
        files["concept"],
        "snomed_concepts",
        ["id", "effectiveTime", "active", "moduleId", "definitionStatusId"],
        transform_row={"active": lambda v: int(v)},
    )

    _load_table(
        conn,
        files["description"],
        "snomed_descriptions",
        [
            "id", "effectiveTime", "active", "moduleId", "conceptId",
            "languageCode", "typeId", "term", "caseSignificanceId",
        ],
        transform_row={"active": lambda v: int(v)},
    )

    _load_table(
        conn,
        files["relationship"],
        "snomed_relationships",
        [
            "id", "effectiveTime", "active", "moduleId", "sourceId",
            "destinationId", "relationshipGroup", "typeId",
            "characteristicTypeId", "modifierId",
        ],
        transform_row={
            "active": lambda v: int(v),
            "relationshipGroup": lambda v: int(v) if v else None,
        },
    )

    if "text_definition" in files:
        _load_table(
            conn,
            files["text_definition"],
            "snomed_text_definitions",
            [
                "id", "effectiveTime", "active", "moduleId", "conceptId",
                "languageCode", "typeId", "term", "caseSignificanceId",
            ],
            transform_row={"active": lambda v: int(v)},
        )

    print("  parsing semantic tags from FSNs ...", file=sys.stderr)
    # The FSN always ends with a parenthesized semantic tag, e.g.
    # "Major depressive disorder (disorder)". Concepts without one are left NULL
    # and are treated as non-matchable by the retrieval layer.
    rows = conn.execute(
        "SELECT conceptId, term FROM snomed_descriptions "
        f"WHERE active = 1 AND typeId = '{FSN_TYPE_ID}'"
    ).fetchall()
    updates = []
    for concept_id, term in rows:
        tag = parse_semantic_tag(term)
        if tag:
            updates.append((tag, concept_id))
    conn.executemany("UPDATE snomed_concepts SET semanticTag = ? WHERE id = ?", updates)
    conn.execute("CREATE INDEX idx_concept_semtag ON snomed_concepts(semanticTag)")
    print(f"    tagged {len(updates)} concepts", file=sys.stderr)

    print("  building FTS index ...", file=sys.stderr)
    conn.executescript(
        """
        INSERT INTO snomed_description_fts(term, conceptId, descriptionId)
        SELECT term, conceptId, id
        FROM snomed_descriptions
        WHERE active = 1 AND languageCode = 'en';
        """
    )

    conn.commit()
    conn.execute("VACUUM")
    conn.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Import SNOMED CT RF2 Snapshot into SQLite")
    parser.add_argument("source", help="Path to SNOMED CT release directory or ZIP file")
    parser.add_argument("--db", default="~/.local/share/gpt-oss-psychiatry/snomedct.db",
                        help="Output SQLite database path")
    args = parser.parse_args(argv)

    source = Path(args.source).expanduser().resolve()
    db_path = Path(args.db).expanduser().resolve()

    tmpdir: tempfile.TemporaryDirectory[Any] | None = None
    try:
        base, tmpdir = _open_source(source)
        snapshot_dir = next(base.rglob("Snapshot"), base / "Snapshot")
        if not snapshot_dir.exists():
            raise FileNotFoundError(f"No Snapshot directory found under {base}")
        build_db(snapshot_dir, db_path)
    finally:
        if tmpdir is not None:
            tmpdir.cleanup()

    print(f"Wrote SNOMED CT database to {db_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
