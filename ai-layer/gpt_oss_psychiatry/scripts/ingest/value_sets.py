#!/usr/bin/env python3
"""
Import certified value sets (C-CDA and eCQM/VSAC Excel releases) into SQLite.

Value sets are curated, certified code lists. They are the admissibility layer
for reasoning: a code may only enter the active patient state if it belongs to a
certified value set. This is safer than open full-text matching against a whole
terminology, which produces clinically dangerous false positives.

Handles the standard VSAC "Value Set Code Lists" sheet layout:
    Value Set Name | Value Set OID | Definition Version | Expansion Version |
    Purpose: Clinical Focus | Purpose: Data Element Scope |
    Purpose: Inclusion Criteria | Purpose: Exclusion Criteria | Code | Description

Usage examples:
  python3 value_sets.py ~/Downloads/c_cda_release_20240809.xlsx.zip
  python3 value_sets.py ~/Downloads/ec_hospip_hospop_unique_vs_20260514.xlsx.zip
  python3 value_sets.py FILE_A FILE_B --db ~/.local/share/gpt-oss-psychiatry/value_sets.db
"""

import argparse
import sqlite3
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

NS = {"main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

DDL = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;

CREATE TABLE IF NOT EXISTS value_sets (
    oid TEXT NOT NULL,
    name TEXT NOT NULL,
    definition_version TEXT,
    expansion_version TEXT,
    clinical_focus TEXT,
    data_element_scope TEXT,
    inclusion_criteria TEXT,
    exclusion_criteria TEXT,
    release TEXT NOT NULL,
    PRIMARY KEY (oid, release)
);

CREATE TABLE IF NOT EXISTS value_set_codes (
    oid TEXT NOT NULL,
    code TEXT NOT NULL,
    description TEXT,
    code_system TEXT,
    release TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_vsc_code ON value_set_codes(code);
CREATE INDEX IF NOT EXISTS idx_vsc_oid ON value_set_codes(oid);
CREATE INDEX IF NOT EXISTS idx_vs_name ON value_sets(name);
"""

EXPECTED_HEADER = "value set name"


def infer_code_system(code: str) -> str:
    """Infer the terminology a code belongs to from its shape.

    SNOMED CT concept IDs are all digits and at least 6 long. ICD-10-CM codes
    start with a letter followed by digits and may contain a dot. LOINC codes end
    with "-" plus a check digit. RxNorm codes are short numerics.
    """
    code = code.strip()
    if not code:
        return "UNKNOWN"
    if "-" in code and code.replace("-", "").isdigit():
        return "LOINC"
    if code.isdigit():
        # SNOMED CT identifiers are long; RxNorm CUIs are comparatively short.
        return "SNOMED_CT" if len(code) >= 6 else "RXNORM"
    if code[0].isalpha() and any(ch.isdigit() for ch in code):
        return "ICD10CM"
    return "UNKNOWN"


def _cell_values(row: ET.Element, shared: list[str]) -> list[str]:
    """Return the string values of one worksheet row."""
    values: list[str] = []
    for cell in row.findall("main:c", NS):
        cell_type = cell.get("t")
        inline = cell.find("main:is", NS)
        value_el = cell.find("main:v", NS)
        if inline is not None:
            text = "".join(t.text or "" for t in inline.iter(f"{MAIN}t"))
        elif value_el is not None:
            text = value_el.text or ""
            if cell_type == "s" and text:
                text = shared[int(text)]
        else:
            text = ""
        values.append(text)
    return values


def _resolve_xlsx(source: Path) -> Path:
    """Return a path to an .xlsx file, extracting it from a zip when needed."""
    if source.suffix.lower() == ".xlsx":
        return source
    if not zipfile.is_zipfile(source):
        raise ValueError(f"Not an .xlsx or .zip file: {source}")
    with zipfile.ZipFile(source) as zf:
        names = [n for n in zf.namelist() if n.endswith(".xlsx")]
        if not names:
            raise ValueError(f"No .xlsx found inside {source}")
        target = Path("/tmp") / Path(names[0]).name
        target.write_bytes(zf.read(names[0]))
        return target


def iter_sheet_rows(xlsx: Path) -> Any:
    """Yield each row of every worksheet as a list of strings."""
    with zipfile.ZipFile(xlsx) as z:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root.findall("main:si", NS):
                shared.append("".join(t.text or "" for t in si.iter(f"{MAIN}t")))
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        rel_map = {r.get("Id"): r.get("Target") for r in rels}
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        for sheet in wb.findall(".//main:sheet", NS):
            rid = sheet.get(
                "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
            )
            target = rel_map[rid]
            path = target if target.startswith("xl/") else "xl/" + target
            root = ET.fromstring(z.read(path))
            for row in root.findall(".//main:row", NS):
                yield _cell_values(row, shared)


def ingest_file(conn: sqlite3.Connection, source: Path, release: str) -> tuple[int, int]:
    """Load one value-set workbook. Returns (value_sets, codes) inserted."""
    xlsx = _resolve_xlsx(source)
    print(f"  reading {xlsx.name} ...", file=sys.stderr)

    value_sets: dict[str, tuple[Any, ...]] = {}
    codes: list[tuple[Any, ...]] = []
    header_seen = False

    for values in iter_sheet_rows(xlsx):
        if len(values) < 10:
            continue
        first = values[0].strip().lower()
        if first == EXPECTED_HEADER:
            header_seen = True
            continue
        if not header_seen:
            continue
        name, oid, defv, expv, focus, scope, incl, excl, code, desc = values[:10]
        if not oid.strip() or not code.strip():
            continue
        value_sets.setdefault(
            oid, (oid, name, defv, expv, focus, scope, incl, excl, release)
        )
        codes.append((oid, code.strip(), desc, infer_code_system(code), release))

    conn.executemany(
        "INSERT OR REPLACE INTO value_sets "
        "(oid, name, definition_version, expansion_version, clinical_focus, "
        " data_element_scope, inclusion_criteria, exclusion_criteria, release) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        list(value_sets.values()),
    )
    conn.executemany(
        "INSERT INTO value_set_codes (oid, code, description, code_system, release) "
        "VALUES (?,?,?,?,?)",
        codes,
    )
    conn.commit()
    return len(value_sets), len(codes)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Import certified value sets into SQLite")
    parser.add_argument("sources", nargs="+", help="Value set .xlsx or .zip files")
    parser.add_argument("--db", default="~/.local/share/gpt-oss-psychiatry/value_sets.db",
                        help="Output SQLite database path")
    parser.add_argument("--release", default=None,
                        help="Release label (defaults to each source file stem)")
    args = parser.parse_args(argv)

    db_path = Path(args.db).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.executescript(DDL)

    total_sets = total_codes = 0
    for src in args.sources:
        source = Path(src).expanduser().resolve()
        release = args.release or source.name.replace(".xlsx.zip", "").replace(".xlsx", "")
        # Re-ingesting a release replaces its previous rows.
        conn.execute("DELETE FROM value_set_codes WHERE release = ?", (release,))
        n_sets, n_codes = ingest_file(conn, source, release)
        print(f"    {n_sets} value sets, {n_codes} codes", file=sys.stderr)
        total_sets += n_sets
        total_codes += n_codes

    conn.commit()
    conn.close()
    print(f"Wrote {total_sets} value sets and {total_codes} codes to {db_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
