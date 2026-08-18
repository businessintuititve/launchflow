#!/usr/bin/env python3
"""Ingest UMLS Semantic Network files as metadata only.

This is NOT a full SNOMED CT distribution. It ingests semantic types and
relationships from `sn_current.tar` for terminology metadata only.

Usage:
  python3 scripts/ingest/umls_semantic_network.py \
      ~/Downloads/sn_current.tar \
      --db ~/.local/share/gpt-oss-psychiatry/umls_semnet.db
"""

import argparse
import csv
import sqlite3
import tarfile
import tempfile
from pathlib import Path

DDL = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;

DROP TABLE IF EXISTS semnet_types;
DROP TABLE IF EXISTS semnet_relations;

CREATE TABLE semnet_types (
    sty TEXT PRIMARY KEY,
    tui TEXT UNIQUE,
    tree_number TEXT,
    definition TEXT,
    usage_note TEXT
);

CREATE TABLE semnet_relations (
    relation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    relation_name TEXT,
    source_sty TEXT,
    target_sty TEXT
);

CREATE INDEX idx_relations_name ON semnet_relations(relation_name);
CREATE INDEX idx_relations_source ON semnet_relations(source_sty);
"""


def ingest(tar_path: Path, db_path: Path) -> tuple[int, int]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.executescript(DDL)
    cur = conn.cursor()

    types_count = 0
    rels_count = 0

    with tempfile.TemporaryDirectory(prefix="semnet_") as tmp:
        with tarfile.open(tar_path, "r") as tf:
            tf.extractall(tmp)
        extracted = Path(tmp)

        # Semantic types: SRDEF (pipe-delimited)
        srdef = next(extracted.rglob("SRDEF"), None)
        if srdef:
            with srdef.open("r", encoding="utf-8", errors="replace") as f:
                reader = csv.reader(f, delimiter="|")
                for row in reader:
                    if len(row) < 6 or row[0].startswith("#"):
                        continue
                    # Format: STY|TUI|TREE|STN|DEF|EXAMPLES|USAGE|UNQ|UNQ2|...
                    cur.execute(
                        """
                        INSERT OR REPLACE INTO semnet_types (sty, tui, tree_number, definition, usage_note)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (row[0], row[1], row[3], row[4], row[6] if len(row) > 6 else ""),
                    )
                    types_count += 1

        # Semantic relations: SRSTR (pipe-delimited)
        srstr = next(extracted.rglob("SRSTR"), None)
        if srstr:
            with srstr.open("r", encoding="utf-8", errors="replace") as f:
                reader = csv.reader(f, delimiter="|")
                for row in reader:
                    if len(row) < 3 or row[0].startswith("#"):
                        continue
                    # Format: relation|source_STY|target_STY
                    cur.execute(
                        """
                        INSERT INTO semnet_relations (relation_name, source_sty, target_sty)
                        VALUES (?, ?, ?)
                        """,
                        (row[0], row[1], row[2]),
                    )
                    rels_count += 1

        conn.commit()
        conn.execute("PRAGMA optimize")
        conn.close()

    return types_count, rels_count


def main() -> None:
    p = argparse.ArgumentParser(description="Ingest UMLS Semantic Network metadata.")
    p.add_argument("source", help="Path to sn_current.tar")
    p.add_argument("--db", default="umls_semnet.db", help="Output SQLite database")
    args = p.parse_args()

    tar_path = Path(args.source).expanduser().resolve()
    db_path = Path(args.db).expanduser().resolve()
    types_count, rels_count = ingest(tar_path, db_path)
    print(f"Ingested {types_count} semantic types and {rels_count} relations into {db_path}")


if __name__ == "__main__":
    main()
