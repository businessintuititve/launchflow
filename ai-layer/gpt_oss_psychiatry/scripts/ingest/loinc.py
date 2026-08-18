#!/usr/bin/env python3
"""Ingest a focused subset of LOINC codes relevant to psychiatry.

Usage:
  python3 scripts/ingest/loinc.py \
      ~/Downloads/Loinc_2.82.zip \
      --db ~/.local/share/gpt-oss-psychiatry/loinc.db

Filters rows whose LONG_COMMON_NAME or SHORTNAME matches a psychiatric/mental
health keyword list. The full LOINC release is large; this script intentionally
keeps only the relevant subset for local CDS work.
"""

import argparse
import csv
import re
import sqlite3
import tempfile
import zipfile
from pathlib import Path

KEYWORDS = [
    "depress", "anxi", "bipolar", "mania", "psychosis", "schizophrenia",
    "adhd", "attention", "hyperactiv", "autism", "ptsd", "trauma",
    "panic", "obsessive", "ocd", "eating disorder", "substance",
    "alcohol", "suicide", "self-harm", "mood", "mental",
    "phq", "gad", "hamd", "madrs", "cage", "audit", "ymrs", "panss",
]
PATTERN = re.compile("|".join(KEYWORDS), re.IGNORECASE)

DDL = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;

DROP TABLE IF EXISTS loinc_codes;

CREATE TABLE loinc_codes (
    loinc_num TEXT PRIMARY KEY,
    component TEXT,
    property TEXT,
    time_aspct TEXT,
    system TEXT,
    scale_typ TEXT,
    method_typ TEXT,
    class TEXT,
    long_common_name TEXT,
    shortname TEXT,
    status TEXT,
    version TEXT
);

CREATE INDEX idx_loinc_class ON loinc_codes(class);
CREATE INDEX idx_loinc_name ON loinc_codes(long_common_name);
"""


def ingest(zip_path: Path, db_path: Path, release: str) -> int:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.executescript(DDL)
    cur = conn.cursor()

    with tempfile.TemporaryDirectory(prefix="loinc_") as tmp:
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(tmp)
        candidates = list(Path(tmp).rglob("Loinc.csv"))
        if not candidates:
            raise FileNotFoundError("Loinc.csv not found in the ZIP")
        csv_path = candidates[0]

        count = 0
        with csv_path.open("r", encoding="utf-8", errors="replace") as f:
            reader = csv.DictReader(f)
            for row in reader:
                name = row.get("LONG_COMMON_NAME", "") or ""
                short = row.get("SHORTNAME", "") or ""
                if not PATTERN.search(name) and not PATTERN.search(short):
                    continue
                cur.execute(
                    """
                    INSERT OR REPLACE INTO loinc_codes
                    (loinc_num, component, property, time_aspct, system, scale_typ,
                     method_typ, class, long_common_name, shortname, status, version)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        row.get("LOINC_NUM", ""),
                        row.get("COMPONENT", ""),
                        row.get("PROPERTY", ""),
                        row.get("TIME_ASPCT", ""),
                        row.get("SYSTEM", ""),
                        row.get("SCALE_TYP", ""),
                        row.get("METHOD_TYP", ""),
                        row.get("CLASS", ""),
                        name,
                        short,
                        row.get("STATUS", ""),
                        release,
                    ),
                )
                count += 1
                if count % 500 == 0:
                    conn.commit()
                    print(f"  ingested {count} codes...", end="\r", flush=True)
        conn.commit()
        conn.execute("PRAGMA optimize")
        conn.close()
    return count


def main() -> None:
    p = argparse.ArgumentParser(description="Ingest psychiatric-relevant LOINC codes.")
    p.add_argument("source", help="Path to Loinc_*.zip")
    p.add_argument("--db", default="loinc.db", help="Output SQLite database")
    p.add_argument("--release", default="Loinc_2.82", help="Release tag")
    args = p.parse_args()

    zip_path = Path(args.source).expanduser().resolve()
    db_path = Path(args.db).expanduser().resolve()
    count = ingest(zip_path, db_path, args.release)
    print(f"\nIngested {count} psychiatric-relevant LOINC codes into {db_path}")


if __name__ == "__main__":
    main()
