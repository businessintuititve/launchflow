#!/usr/bin/env python3
"""
Query a local RxNorm SQLite database.

Examples:
  python3 rxnorm_search.py ~/rxnorm.db sertraline
  python3 rxnorm_search.py ~/rxnorm.db "Zoloft" --details
"""

import argparse
import json
import sqlite3
from pathlib import Path

PREFERRED_TTYS = ("IN","PIN","MIN","SCD","SBD","SCDF","SBDF","BN","DF","DFG")

def connect(db):
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    return con

def search_terms(con, query, limit=20):
    # Exact name first.
    rows = con.execute("""
        SELECT RXCUI, STR, TTY, SAB, SUPPRESS
        FROM rxnconso
        WHERE STR = ? COLLATE NOCASE
          AND COALESCE(SUPPRESS,'') != 'Y'
        ORDER BY CASE TTY
            WHEN 'IN' THEN 1 WHEN 'PIN' THEN 2 WHEN 'MIN' THEN 3
            WHEN 'SCD' THEN 4 WHEN 'SBD' THEN 5 WHEN 'BN' THEN 6
            ELSE 20 END,
            STR
        LIMIT ?
    """, (query, limit)).fetchall()

    if rows:
        return rows

    # FTS if present.
    try:
        safe = '"' + query.replace('"', '""') + '"'
        rows = con.execute("""
            SELECT RXCUI, STR, TTY, SAB, '' AS SUPPRESS
            FROM rxn_strings_fts
            WHERE rxn_strings_fts MATCH ?
            LIMIT ?
        """, (safe, limit)).fetchall()
        if rows:
            return rows
    except sqlite3.OperationalError:
        pass

    # Prefix/substring fallback.
    return con.execute("""
        SELECT RXCUI, STR, TTY, SAB, SUPPRESS
        FROM rxnconso
        WHERE STR LIKE ? COLLATE NOCASE
          AND COALESCE(SUPPRESS,'') != 'Y'
        ORDER BY LENGTH(STR), STR
        LIMIT ?
    """, (f"%{query}%", limit)).fetchall()

def concept_names(con, rxcui, limit=50):
    return con.execute("""
        SELECT STR, TTY, SAB, RXAUI
        FROM rxnconso
        WHERE RXCUI = ?
          AND COALESCE(SUPPRESS,'') != 'Y'
        ORDER BY CASE TTY
            WHEN 'IN' THEN 1 WHEN 'PIN' THEN 2 WHEN 'MIN' THEN 3
            WHEN 'SCD' THEN 4 WHEN 'SBD' THEN 5 WHEN 'BN' THEN 6
            ELSE 20 END,
            STR
        LIMIT ?
    """, (rxcui, limit)).fetchall()

def concept_relationships(con, rxcui, limit=100):
    return con.execute("""
        SELECT
            r.RXCUI1, r.REL, r.RELA, r.RXCUI2, r.SAB,
            c1.STR AS NAME1,
            c2.STR AS NAME2
        FROM rxnrel r
        LEFT JOIN rxnconso c1
          ON c1.RXCUI = r.RXCUI1 AND c1.SAB='RXNORM'
        LEFT JOIN rxnconso c2
          ON c2.RXCUI = r.RXCUI2 AND c2.SAB='RXNORM'
        WHERE (r.RXCUI1 = ? OR r.RXCUI2 = ?)
          AND COALESCE(r.SUPPRESS,'') != 'Y'
        GROUP BY r.RUI
        LIMIT ?
    """, (rxcui, rxcui, limit)).fetchall()

def concept_attributes(con, rxcui, limit=100):
    return con.execute("""
        SELECT ATN, ATV, SAB
        FROM rxnsat
        WHERE RXCUI = ?
          AND COALESCE(SUPPRESS,'') != 'Y'
        ORDER BY ATN
        LIMIT ?
    """, (rxcui, limit)).fetchall()

def build_context(con, query, max_concepts=5):
    hits = search_terms(con, query, max_concepts)
    result = {
        "source": "NLM RxNorm Prescribable Content",
        "query": query,
        "matches": []
    }

    seen = set()
    for hit in hits:
        rxcui = hit["RXCUI"]
        if rxcui in seen:
            continue
        seen.add(rxcui)

        names = [dict(r) for r in concept_names(con, rxcui, 12)]
        attrs = [dict(r) for r in concept_attributes(con, rxcui, 20)]
        rels = [dict(r) for r in concept_relationships(con, rxcui, 30)]

        result["matches"].append({
            "RXCUI": rxcui,
            "matched_name": hit["STR"],
            "matched_type": hit["TTY"],
            "names": names,
            "attributes": attrs,
            "relationships": rels
        })

        if len(result["matches"]) >= max_concepts:
            break

    return result

def main():
    p = argparse.ArgumentParser()
    p.add_argument("db")
    p.add_argument("query")
    p.add_argument("--details", action="store_true")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()

    con = connect(Path(args.db).expanduser())
    try:
        if args.details or args.json:
            data = build_context(con, args.query)
            if args.json:
                print(json.dumps(data, indent=2, ensure_ascii=False))
            else:
                print(f"\nRxNorm matches for: {args.query}\n")
                for m in data["matches"]:
                    print(f"RXCUI {m['RXCUI']} — {m['matched_name']} [{m['matched_type']}]")
                    print("  Names:")
                    for n in m["names"][:8]:
                        print(f"    - {n['STR']} [{n['TTY']}] ({n['SAB']})")
                    print("  Attributes:")
                    for a in m["attributes"][:8]:
                        print(f"    - {a['ATN']}: {a['ATV']}")
                    print("  Relationships:")
                    for r in m["relationships"][:10]:
                        other = r["NAME2"] if r["RXCUI1"] == m["RXCUI"] else r["NAME1"]
                        print(f"    - {r['RELA'] or r['REL']}: {other or '(unnamed concept)'}")
                    print()
        else:
            for row in search_terms(con, args.query):
                print(f"{row['RXCUI']}\t{row['TTY']}\t{row['STR']}\t{row['SAB']}")
    finally:
        con.close()

if __name__ == "__main__":
    main()
