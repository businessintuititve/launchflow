#!/usr/bin/env python3
"""
Import the NLM RxNorm Prescribable Content RRF files into a local SQLite database.

Works directly from either:
  1) the RxNorm ZIP file, or
  2) an already-unzipped RxNorm folder.

Usage examples:
  python3 rxnorm_import.py ~/Downloads/RxNorm_full_prescribe_08032026.zip
  python3 rxnorm_import.py ~/Downloads/RxNorm_full_prescribe_08032026

Optional output:
  python3 rxnorm_import.py SOURCE --db ~/rxnorm.db
"""

import argparse
import csv
import os
import sqlite3
import sys
import tempfile
import zipfile
from pathlib import Path

CONSO_COLUMNS = [
    "RXCUI","LAT","TS","LUI","STT","SUI","ISPREF","RXAUI","SAUI","SCUI","SDUI",
    "SAB","TTY","CODE","STR","SRL","SUPPRESS","CVF"
]
REL_COLUMNS = [
    "RXCUI1","RXAUI1","STYPE1","REL","RXCUI2","RXAUI2","STYPE2","RELA","RUI",
    "SRUI","SAB","SL","DIR","RG","SUPPRESS","CVF"
]
SAT_COLUMNS = [
    "RXCUI","LUI","SUI","RXAUI","STYPE","CODE","ATUI","SATUI","ATN","SAB","ATV",
    "SUPPRESS","CVF"
]

DDL = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;
PRAGMA temp_store=MEMORY;

DROP TABLE IF EXISTS rxnconso;
DROP TABLE IF EXISTS rxnrel;
DROP TABLE IF EXISTS rxnsat;
DROP TABLE IF EXISTS rxn_strings_fts;

CREATE TABLE rxnconso (
    RXCUI TEXT NOT NULL,
    LAT TEXT NOT NULL,
    TS TEXT,
    LUI TEXT,
    STT TEXT,
    SUI TEXT,
    ISPREF TEXT,
    RXAUI TEXT NOT NULL,
    SAUI TEXT,
    SCUI TEXT,
    SDUI TEXT,
    SAB TEXT NOT NULL,
    TTY TEXT NOT NULL,
    CODE TEXT NOT NULL,
    STR TEXT NOT NULL,
    SRL TEXT,
    SUPPRESS TEXT,
    CVF TEXT
);

CREATE TABLE rxnrel (
    RXCUI1 TEXT,
    RXAUI1 TEXT,
    STYPE1 TEXT,
    REL TEXT,
    RXCUI2 TEXT,
    RXAUI2 TEXT,
    STYPE2 TEXT,
    RELA TEXT,
    RUI TEXT,
    SRUI TEXT,
    SAB TEXT NOT NULL,
    SL TEXT,
    DIR TEXT,
    RG TEXT,
    SUPPRESS TEXT,
    CVF TEXT
);

CREATE TABLE rxnsat (
    RXCUI TEXT,
    LUI TEXT,
    SUI TEXT,
    RXAUI TEXT,
    STYPE TEXT,
    CODE TEXT,
    ATUI TEXT,
    SATUI TEXT,
    ATN TEXT NOT NULL,
    SAB TEXT NOT NULL,
    ATV TEXT,
    SUPPRESS TEXT,
    CVF TEXT
);
"""

INDEX_DDL = """
CREATE INDEX IF NOT EXISTS idx_conso_rxcui ON rxnconso(RXCUI);
CREATE INDEX IF NOT EXISTS idx_conso_str_nocase ON rxnconso(STR COLLATE NOCASE);
CREATE INDEX IF NOT EXISTS idx_conso_tty ON rxnconso(TTY);
CREATE INDEX IF NOT EXISTS idx_conso_sab ON rxnconso(SAB);

CREATE INDEX IF NOT EXISTS idx_rel_rxcui1 ON rxnrel(RXCUI1);
CREATE INDEX IF NOT EXISTS idx_rel_rxcui2 ON rxnrel(RXCUI2);
CREATE INDEX IF NOT EXISTS idx_rel_rela ON rxnrel(RELA);

CREATE INDEX IF NOT EXISTS idx_sat_rxcui ON rxnsat(RXCUI);
CREATE INDEX IF NOT EXISTS idx_sat_atn ON rxnsat(ATN);
"""

def locate_rrf(root: Path) -> Path:
    candidates = list(root.rglob("RXNCONSO.RRF"))
    if not candidates:
        raise FileNotFoundError("Could not find RXNCONSO.RRF in the supplied source.")
    rrf_dir = candidates[0].parent
    for filename in ("RXNCONSO.RRF", "RXNREL.RRF", "RXNSAT.RRF"):
        if not (rrf_dir / filename).exists():
            raise FileNotFoundError(f"Missing {filename} in {rrf_dir}")
    return rrf_dir

def iter_rrf(path: Path, expected_columns: int):
    # RRF rows end with a trailing |, producing one final empty value.
    with path.open("r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.reader(f, delimiter="|", quoting=csv.QUOTE_NONE)
        for lineno, row in enumerate(reader, 1):
            if row and row[-1] == "":
                row = row[:-1]
            if len(row) != expected_columns:
                raise ValueError(
                    f"{path.name}:{lineno}: expected {expected_columns} fields, got {len(row)}"
                )
            yield tuple(row)

def bulk_import(conn, table, columns, path, chunk_size=10000):
    placeholders = ",".join(["?"] * len(columns))
    sql = f"INSERT INTO {table} ({','.join(columns)}) VALUES ({placeholders})"
    cur = conn.cursor()
    batch = []
    count = 0

    for row in iter_rrf(path, len(columns)):
        batch.append(row)
        if len(batch) >= chunk_size:
            cur.executemany(sql, batch)
            conn.commit()
            count += len(batch)
            print(f"  {table}: {count:,} rows", end="\r", flush=True)
            batch.clear()

    if batch:
        cur.executemany(sql, batch)
        conn.commit()
        count += len(batch)

    print(f"  {table}: {count:,} rows imported")
    return count

def build_fts(conn):
    try:
        conn.execute("""
            CREATE VIRTUAL TABLE rxn_strings_fts
            USING fts5(RXCUI UNINDEXED, STR, TTY UNINDEXED, SAB UNINDEXED)
        """)
        conn.execute("""
            INSERT INTO rxn_strings_fts (RXCUI, STR, TTY, SAB)
            SELECT RXCUI, STR, TTY, SAB
            FROM rxnconso
            WHERE COALESCE(SUPPRESS,'') != 'Y'
        """)
        conn.commit()
        print("  FTS5 full-text search index created")
        return True
    except sqlite3.OperationalError as e:
        print(f"  FTS5 unavailable ({e}); normal indexed search will still work.")
        return False

def main():
    p = argparse.ArgumentParser()
    p.add_argument("source", help="RxNorm ZIP or extracted folder")
    p.add_argument("--db", default="rxnorm.db", help="SQLite output path (default: ./rxnorm.db)")
    args = p.parse_args()

    source = Path(args.source).expanduser().resolve()
    db_path = Path(args.db).expanduser().resolve()

    if not source.exists():
        sys.exit(f"Source not found: {source}")

    temp_ctx = None
    if source.is_file() and source.suffix.lower() == ".zip":
        temp_ctx = tempfile.TemporaryDirectory(prefix="rxnorm_")
        extract_root = Path(temp_ctx.name)
        print(f"Extracting {source.name}...")
        with zipfile.ZipFile(source) as zf:
            zf.extractall(extract_root)
        rrf_dir = locate_rrf(extract_root)
    elif source.is_dir():
        rrf_dir = locate_rrf(source)
    else:
        sys.exit("Source must be a .zip file or an extracted RxNorm directory.")

    print(f"RRF source: {rrf_dir}")
    print(f"Database:   {db_path}")

    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        print("Existing database will be replaced.")

    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(DDL)

        print("Importing RXNCONSO...")
        bulk_import(conn, "rxnconso", CONSO_COLUMNS, rrf_dir / "RXNCONSO.RRF")

        print("Importing RXNREL...")
        bulk_import(conn, "rxnrel", REL_COLUMNS, rrf_dir / "RXNREL.RRF")

        print("Importing RXNSAT...")
        bulk_import(conn, "rxnsat", SAT_COLUMNS, rrf_dir / "RXNSAT.RRF")

        print("Building indexes...")
        conn.executescript(INDEX_DDL)
        conn.commit()

        print("Building full-text index...")
        build_fts(conn)

        conn.execute("PRAGMA optimize")
        conn.commit()

        print("\nImport complete.")
        print(f"SQLite knowledge base: {db_path}")
    finally:
        conn.close()
        if temp_ctx is not None:
            temp_ctx.cleanup()

if __name__ == "__main__":
    main()
