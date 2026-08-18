#!/usr/bin/env python3
"""Ingest DailyMed SPL (Structured Product Label) files into a local SQLite DB.

This is intentionally scoped to psychiatric-relevant active ingredients so the
initial database stays small enough to iterate on locally.

Usage:
  python3 scripts/ingest/dailymed_spl.py \
      /Users/me./Downloads/dm_spl_monthly_update_jul2026 \
      --db ~/.local/share/gpt-oss-psychiatry/dailymed_spl.db

The script scans `prescription/` subfolders, unzips each label, and extracts
selected high-value sections. It records provenance metadata (setId, version,
effectiveTime) for every extracted proposition.
"""

import argparse
import os
import re
import sqlite3
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

# Active ingredients we care about for the MDD medication space.
PSYCHIATRIC_INGREDIENTS = {
    "sertraline", "fluoxetine", "escitalopram", "citalopram",
    "bupropion", "venlafaxine", "mirtazapine", "paroxetine",
    "duloxetine", "desvenlafaxine", "vilazodone", "vortioxetine",
    "aripiprazole", "quetiapine", "olanzapine", "risperidone",
    "lithium", "lamotrigine", "lurasidone",
}


def _has_psychiatric_ingredient(ingredients: set[str]) -> bool:
    """Return True if any ingredient matches the psychiatric list (salt-tolerant)."""
    for raw in ingredients:
        norm = re.sub(r"\s+(hydrochloride|hcl|maleate|fumarate|succinate|sulfate|besylate|olamine)$", "", raw.lower())
        if norm in PSYCHIATRIC_INGREDIENTS:
            return True
        # Allow substring match for salts/stereoisomers not in the base list.
        if any(base in norm for base in PSYCHIATRIC_INGREDIENTS):
            return True
    return False


# LOINC section codes we want from the SPL (text only, not tables/figures).
SECTION_CODES = {
    "34066-1": "boxed_warnings",
    "34067-9": "indications_usage",
    "34068-7": "dosage_administration",
    "34069-5": "warnings_precautions",
    "34070-3": "contraindications",
    "34071-1": "adverse_reactions",
    "34072-9": "drug_interactions",
    "34073-7": "use_specific_populations",
    "34083-6": "overdosage",
    "42232-9": "pharmacodynamics",
    "42227-9": "pharmacokinetics",
    "43685-7": "description",
    "59845-8": "medication_guide",
}

DDL = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;

DROP TABLE IF EXISTS spl_labels;
DROP TABLE IF EXISTS spl_sections;
DROP TABLE IF EXISTS spl_ingredients;

CREATE TABLE spl_labels (
    set_id TEXT PRIMARY KEY,
    version_number TEXT,
    effective_time TEXT,
    product_name TEXT,
    title TEXT,
    source_path TEXT,
    source_release TEXT
);

CREATE TABLE spl_ingredients (
    set_id TEXT NOT NULL,
    ingredient_name TEXT NOT NULL,
    PRIMARY KEY (set_id, ingredient_name),
    FOREIGN KEY (set_id) REFERENCES spl_labels(set_id)
);

CREATE TABLE spl_sections (
    set_id TEXT NOT NULL,
    loinc_code TEXT NOT NULL,
    section_key TEXT NOT NULL,
    title TEXT,
    text TEXT,
    PRIMARY KEY (set_id, loinc_code),
    FOREIGN KEY (set_id) REFERENCES spl_labels(set_id)
);

CREATE INDEX idx_ingredient ON spl_ingredients(ingredient_name);
CREATE INDEX idx_section_code ON spl_sections(section_key);
CREATE INDEX idx_section_set ON spl_sections(set_id);
"""


def strip_ns(tag: str) -> str:
    """Return local tag name without namespace."""
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


def iter_text(elem: ET.Element) -> str:
    """Concatenate paragraph/table text, ignoring nested tags."""
    parts: list[str] = []
    for child in elem.iter():
        tag = strip_ns(child.tag)
        if tag in ("paragraph", "tr", "td", "th", "content"):
            text = (child.text or "").strip()
            if text:
                parts.append(text)
        if child.tail:
            tail = child.tail.strip()
            if tail:
                parts.append(tail)
    return " ".join(parts)


def parse_label(xml_path: Path) -> dict | None:
    """Parse one SPL XML file and return structured metadata."""
    try:
        tree = ET.parse(xml_path)
    except ET.ParseError:
        return None

    root = tree.getroot()
    nsmap = {"h": "urn:hl7-org:v3"}

    set_id_el = root.find(".//h:setId", nsmap)
    version_el = root.find(".//h:versionNumber", nsmap)
    effective_el = root.find(".//h:effectiveTime", nsmap)
    title_el = root.find(".//h:title", nsmap)
    product_el = root.find(".//h:manufacturedProduct/.//h:name", nsmap)

    set_id = set_id_el.get("root") if set_id_el is not None else None
    if not set_id:
        return None

    ingredients: set[str] = set()
    for ing in root.iter():
        if strip_ns(ing.tag) == "ingredientSubstance":
            name_el = next(
                (c for c in ing if strip_ns(c.tag) == "name"), None
            )
            if name_el is not None and name_el.text:
                ingredients.add(name_el.text.strip().lower())

    sections: list[dict] = []
    for section in root.iter():
        if strip_ns(section.tag) != "section":
            continue
        code_el = next(
            (c for c in section if strip_ns(c.tag) == "code"), None
        )
        if code_el is None:
            continue
        code = code_el.get("code")
        if code not in SECTION_CODES:
            continue
        title_el = next(
            (c for c in section if strip_ns(c.tag) == "title"), None
        )
        text = iter_text(section)
        sections.append({
            "loinc_code": code,
            "section_key": SECTION_CODES[code],
            "title": (title_el.text or "").strip() if title_el is not None else "",
            "text": re.sub(r"\s+", " ", text).strip()[:10000],  # cap early for prototype
        })

    return {
        "set_id": set_id,
        "version_number": (version_el.get("value") if version_el is not None else ""),
        "effective_time": (effective_el.get("value") if effective_el is not None else ""),
        "product_name": (product_el.text or "").strip() if product_el is not None else "",
        "title": (title_el.text or "").strip() if title_el is not None else "",
        "ingredients": ingredients,
        "sections": sections,
    }


def ingest(source_dir: Path, db_path: Path, release: str) -> tuple[int, int]:
    """Ingest psychiatric-relevant SPL labels into SQLite."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.executescript(DDL)
    cur = conn.cursor()

    prescription_dir = source_dir / "prescription"
    if not prescription_dir.exists():
        raise FileNotFoundError(f"Expected {prescription_dir}")

    zip_paths = sorted(prescription_dir.glob("*.zip"))
    labels_seen = 0
    labels_ingested = 0

    for zip_path in zip_paths:
        with tempfile.TemporaryDirectory(prefix="spl_") as tmp:
            with zipfile.ZipFile(zip_path) as zf:
                zf.extractall(tmp)
            xml_files = list(Path(tmp).rglob("*.xml"))
            for xml_file in xml_files:
                labels_seen += 1
                parsed = parse_label(xml_file)
                if parsed is None:
                    continue
                if not _has_psychiatric_ingredient(parsed["ingredients"]):
                    continue

                cur.execute(
                    """
                    INSERT OR REPLACE INTO spl_labels
                    (set_id, version_number, effective_time, product_name, title, source_path, source_release)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        parsed["set_id"],
                        parsed["version_number"],
                        parsed["effective_time"],
                        parsed["product_name"],
                        parsed["title"],
                        str(zip_path),
                        release,
                    ),
                )
                for ing in parsed["ingredients"]:
                    cur.execute(
                        "INSERT OR IGNORE INTO spl_ingredients (set_id, ingredient_name) VALUES (?, ?)",
                        (parsed["set_id"], ing),
                    )
                for sec in parsed["sections"]:
                    cur.execute(
                        """
                        INSERT OR REPLACE INTO spl_sections
                        (set_id, loinc_code, section_key, title, text)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (parsed["set_id"], sec["loinc_code"], sec["section_key"], sec["title"], sec["text"]),
                    )
                labels_ingested += 1
                if labels_ingested % 100 == 0:
                    print(f"  ingested {labels_ingested} psychiatric labels...", end="\r", flush=True)
            conn.commit()

    conn.execute("PRAGMA optimize")
    conn.close()
    return labels_seen, labels_ingested


def main() -> None:
    p = argparse.ArgumentParser(description="Ingest DailyMed SPL labels for psychiatric medications.")
    p.add_argument("source", help="Path to extracted dm_spl_monthly_update folder")
    p.add_argument("--db", default="dailymed_spl.db", help="Output SQLite database")
    p.add_argument("--release", default="dm_spl_monthly_update_jul2026", help="Release tag")
    args = p.parse_args()

    source = Path(args.source).expanduser().resolve()
    db = Path(args.db).expanduser().resolve()
    seen, ingested = ingest(source, db, args.release)
    print(f"\nSaw {seen} labels; ingested {ingested} psychiatric-relevant labels into {db}")


if __name__ == "__main__":
    main()
