#!/usr/bin/env python3
"""Ingest Drugs@FDA downloadable dataset into a local SQLite DB.

The dataset contains ~12 relational tables covering applications, products,
submissions, marketing status, therapeutic equivalence, and application
documents. This script ingests the full dataset but indexes by active
ingredient so psychiatric-relevant medications can be retrieved efficiently.

Usage:
  python3 scripts/ingest/drugsatfda.py \
      ~/Downloads/dafdata20260807 \
      --db ~/.local/share/gpt-oss-psychiatry/drugsatfda.db
"""

import argparse
import csv
import re
import sqlite3
import sys
from pathlib import Path

DDL = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;

DROP TABLE IF EXISTS fda_applications;
DROP TABLE IF EXISTS fda_products;
DROP TABLE IF EXISTS fda_submissions;
DROP TABLE IF EXISTS fda_marketing_status;
DROP TABLE IF EXISTS fda_te;
DROP TABLE IF EXISTS fda_application_docs;

CREATE TABLE fda_applications (
    appl_no TEXT PRIMARY KEY,
    appl_type TEXT,
    appl_public_notes TEXT,
    sponsor_name TEXT
);

CREATE TABLE fda_products (
    appl_no TEXT NOT NULL,
    product_no TEXT NOT NULL,
    form TEXT,
    strength TEXT,
    reference_drug INTEGER,
    drug_name TEXT,
    active_ingredient TEXT,
    reference_standard INTEGER,
    PRIMARY KEY (appl_no, product_no)
);

CREATE TABLE fda_submissions (
    appl_no TEXT NOT NULL,
    submission_class_code_id TEXT,
    submission_type TEXT,
    submission_no TEXT,
    submission_status TEXT,
    submission_status_date TEXT,
    submissions_public_notes TEXT,
    review_priority TEXT,
    PRIMARY KEY (appl_no, submission_type, submission_no)
);

CREATE TABLE fda_marketing_status (
    marketing_status_id INTEGER,
    appl_no TEXT NOT NULL,
    product_no TEXT NOT NULL,
    PRIMARY KEY (marketing_status_id, appl_no, product_no)
);

CREATE TABLE fda_te (
    appl_no TEXT NOT NULL,
    product_no TEXT NOT NULL,
    marketing_status_id INTEGER,
    te_code TEXT,
    PRIMARY KEY (appl_no, product_no)
);

CREATE TABLE fda_application_docs (
    application_docs_id INTEGER PRIMARY KEY,
    application_docs_type_id INTEGER,
    appl_no TEXT NOT NULL,
    submission_type TEXT,
    submission_no TEXT,
    application_docs_title TEXT,
    application_docs_url TEXT,
    application_docs_date TEXT
);

CREATE INDEX idx_products_ingredient ON fda_products(active_ingredient);
CREATE INDEX idx_products_drug_name ON fda_products(drug_name);
CREATE INDEX idx_submissions_appl ON fda_submissions(appl_no);
CREATE INDEX idx_docs_appl ON fda_application_docs(appl_no);
CREATE INDEX idx_marketing_appl ON fda_marketing_status(appl_no);
"""

TABLES = [
    ("fda_applications", "Applications.txt", 4),
    ("fda_products", "Products.txt", 8),
    ("fda_submissions", "Submissions.txt", 8),
    ("fda_marketing_status", "MarketingStatus.txt", 3),
    ("fda_te", "TE.txt", 4),
    ("fda_application_docs", "ApplicationDocs.txt", 8),
]


def clean_row(row: dict[str, str] | list[str], expected: int) -> tuple[str, ...]:
    if isinstance(row, dict):
        # csv.DictReader may aggregate extra fields under None; ignore them.
        values = [
            v.strip() for k, v in row.items() if k is not None and isinstance(v, str)
        ]
    else:
        values = [v.strip() for v in row if isinstance(v, str)]
    if len(values) < expected:
        values.extend([""] * (expected - len(values)))
    elif len(values) > expected:
        values = values[:expected]
    return tuple(values)


def ingest(source_dir: Path, db_path: Path) -> dict[str, int]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.executescript(DDL)
    cur = conn.cursor()

    counts: dict[str, int] = {}
    for table, filename, expected_cols in TABLES:
        path = source_dir / filename
        if not path.exists():
            print(f"Warning: {path} not found, skipping {table}", file=sys.stderr)
            continue
        count = 0
        with path.open("r", encoding="utf-8", errors="replace", newline="") as f:
            reader = csv.DictReader(f, delimiter="\t")
            placeholders = ",".join(["?"] * expected_cols)
            for row in reader:
                values = clean_row(row, expected_cols)
                try:
                    cur.execute(
                        f"INSERT INTO {table} VALUES ({placeholders})",
                        values,
                    )
                    count += 1
                except sqlite3.IntegrityError:
                    # Primary-key collisions in lookup/duplicate rows are skipped.
                    pass
                if count % 10_000 == 0:
                    conn.commit()
                    print(f"  {table}: {count:,} rows", end="\r", flush=True)
        conn.commit()
        counts[table] = count
        print(f"  {table}: {count:,} rows")

    conn.execute("PRAGMA optimize")
    conn.close()
    return counts


def main() -> None:
    p = argparse.ArgumentParser(description="Ingest Drugs@FDA relational dataset.")
    p.add_argument("source", help="Path to extracted dafdata folder")
    p.add_argument("--db", default="drugsatfda.db", help="Output SQLite database")
    args = p.parse_args()

    source = Path(args.source).expanduser().resolve()
    db = Path(args.db).expanduser().resolve()
    counts = ingest(source, db)
    print(f"\nDrugs@FDA database created: {db}")
    for table, count in counts.items():
        print(f"  {table}: {count:,} rows")


if __name__ == "__main__":
    main()
