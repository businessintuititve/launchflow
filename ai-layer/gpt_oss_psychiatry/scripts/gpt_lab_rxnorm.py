#!/usr/bin/env python3
"""
Controlled gpt-oss lab with explicit, LOCAL RxNorm retrieval.

Important experimental design:
- gpt-oss does NOT automatically receive the whole RxNorm database.
- Use /rx <term> to inspect RxNorm.
- Use /use-rx <term> to add a bounded RxNorm retrieval result to the active context.
- Use /clear-rx to remove all retrieved RxNorm context.
- Use /reset to reset conversation while retaining the reasoning policy.
"""

import json
import sqlite3
import urllib.request
from urllib.error import HTTPError, URLError
from pathlib import Path

MODEL = "gpt-oss:20b"
OLLAMA_URL = "http://localhost:11434/api/chat"
DB_PATH = Path.home() / "rxnorm.db"

POLICY = """
You are operating inside a controlled reasoning experiment.

Separate four information sources:
1. USER-PROVIDED EVIDENCE: facts explicitly provided by the user.
2. RETRIEVED KNOWLEDGE: records explicitly labeled as retrieved from RxNorm.
3. PRIOR MODEL KNOWLEDGE: information coming from your pretrained model.
4. INFERENCE: conclusions derived from the above.

Do not blur these sources.

For every user input, evaluate uncertainty at two levels:

INTENT SUFFICIENCY
Can the user's likely goal be identified with reasonable confidence?

CONCLUSION SUFFICIENCY
Is there enough evidence to reach a substantive conclusion?

If intent is unclear:
- Do not choose an interpretation.
- Do not elaborate on possible meanings.
- Ask one short clarification question.

If intent is clear but evidence is insufficient:
- Do not make a substantive conclusion.
- Do not invent missing facts.
- Do not enumerate possible causes yet.
- Do not provide a differential unless explicitly requested.
- Ask the single highest-information question first.
- Prefer a question that maximally distinguishes plausible branches.
- Only generate candidate explanations after enough discriminating evidence exists.
- Evidence should precede branch expansion.

If both are sufficient:
- Proceed with the best-supported reasoning path.
- Keep conclusions proportional to evidence.

GENERAL RULES
- Never treat a plausible interpretation as established fact.
- Preserve warranted uncertainty.
- Avoid unnecessary branching.
- Do not select a branch unless evidence supports it.
- A previously rejected branch may become active again only if new evidence justifies reopening it.
- RxNorm is a terminology/drug-concept source, not a complete prescribing guideline or clinical decision-support source.
- Do not infer dosing, safety, efficacy, contraindications, or treatment recommendations merely because a drug exists in RxNorm.
- Respond naturally unless the user asks to see the internal source classification.
""".strip()

def initial_messages():
    return [
        {
            "role": "user",
            "content": (
                "Use this interaction policy for the entire conversation. "
                "Apply it to later messages without repeating it:\n\n" + POLICY
            ),
        },
        {
            "role": "assistant",
            "content": "Understood. I will apply that interaction policy.",
        },
    ]

messages = initial_messages()
rx_contexts = []

def db_connect():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"RxNorm database not found at {DB_PATH}. "
            "Run rxnorm_import.py first or change DB_PATH in this file."
        )
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def search_rxnorm(query, limit=8):
    con = db_connect()
    try:
        rows = con.execute("""
            SELECT RXCUI, STR, TTY, SAB
            FROM rxnconso
            WHERE STR = ? COLLATE NOCASE
              AND COALESCE(SUPPRESS,'') != 'Y'
            ORDER BY CASE TTY
                WHEN 'IN' THEN 1 WHEN 'PIN' THEN 2 WHEN 'MIN' THEN 3
                WHEN 'SCD' THEN 4 WHEN 'SBD' THEN 5 WHEN 'BN' THEN 6
                ELSE 20 END
            LIMIT ?
        """, (query, limit)).fetchall()

        if not rows:
            rows = con.execute("""
                SELECT RXCUI, STR, TTY, SAB
                FROM rxnconso
                WHERE STR LIKE ? COLLATE NOCASE
                  AND COALESCE(SUPPRESS,'') != 'Y'
                ORDER BY LENGTH(STR), STR
                LIMIT ?
            """, (f"%{query}%", limit)).fetchall()

        return [dict(r) for r in rows]
    finally:
        con.close()

def retrieve_rxnorm(query, max_concepts=3):
    con = db_connect()
    try:
        hits = search_rxnorm(query, max_concepts * 3)
        seen = set()
        concepts = []

        for hit in hits:
            rxcui = hit["RXCUI"]
            if rxcui in seen:
                continue
            seen.add(rxcui)

            names = [
                dict(r) for r in con.execute("""
                    SELECT STR, TTY, SAB
                    FROM rxnconso
                    WHERE RXCUI = ?
                      AND COALESCE(SUPPRESS,'') != 'Y'
                    ORDER BY CASE TTY
                        WHEN 'IN' THEN 1 WHEN 'PIN' THEN 2 WHEN 'MIN' THEN 3
                        WHEN 'SCD' THEN 4 WHEN 'SBD' THEN 5 WHEN 'BN' THEN 6
                        ELSE 20 END,
                        STR
                    LIMIT 12
                """, (rxcui,)).fetchall()
            ]

            attrs = [
                dict(r) for r in con.execute("""
                    SELECT ATN, ATV, SAB
                    FROM rxnsat
                    WHERE RXCUI = ?
                      AND COALESCE(SUPPRESS,'') != 'Y'
                    ORDER BY ATN
                    LIMIT 15
                """, (rxcui,)).fetchall()
            ]

            rels = [
                dict(r) for r in con.execute("""
                    SELECT RXCUI1, REL, RELA, RXCUI2, SAB
                    FROM rxnrel
                    WHERE (RXCUI1 = ? OR RXCUI2 = ?)
                      AND COALESCE(SUPPRESS,'') != 'Y'
                    LIMIT 20
                """, (rxcui, rxcui)).fetchall()
            ]

            concepts.append({
                "RXCUI": rxcui,
                "matched_name": hit["STR"],
                "matched_type": hit["TTY"],
                "names": names,
                "attributes": attrs,
                "relationships": rels,
            })

            if len(concepts) >= max_concepts:
                break

        return {
            "source": "NLM RxNorm Prescribable Content — LOCAL RETRIEVAL",
            "query": query,
            "concepts": concepts,
        }
    finally:
        con.close()

def build_request_messages():
    out = list(messages)
    if rx_contexts:
        knowledge_text = (
            "RETRIEVED KNOWLEDGE CONTEXT\n"
            "The following records were explicitly retrieved from the local RxNorm database. "
            "Treat them as terminology/drug-concept knowledge only. Do not interpret them as "
            "clinical prescribing guidance.\n\n"
            + json.dumps(rx_contexts, ensure_ascii=False, indent=2)
        )
        # User-role injection avoids the Harmony parser system/developer-role issue
        # observed with this local gpt-oss/Ollama setup.
        out.insert(2, {"role": "user", "content": knowledge_text})
        out.insert(3, {"role": "assistant", "content": "Retrieved RxNorm context received."})
    return out

def ask(text):
    user_message = {"role": "user", "content": text}
    messages.append(user_message)

    payload = {
        "model": MODEL,
        "messages": build_request_messages(),
        "stream": False,
        "keep_alive": "10m",
    }

    req = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=180) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as e:
        messages.pop()
        print(f"\n[Ollama HTTP {e.code}]")
        print(e.read().decode("utf-8", errors="replace") or "No error body.")
        return None
    except (URLError, TimeoutError) as e:
        messages.pop()
        print(f"\n[Ollama connection error] {e}")
        return None

    answer = result.get("message", {}).get("content", "").strip()
    if not answer:
        answer = "[Model returned no visible content.]"

    messages.append({"role": "assistant", "content": answer})
    return answer

def reset():
    global messages
    messages = initial_messages()
    print("Conversation reset. RxNorm contexts retained.")

print("Controlled gpt-oss + RxNorm lab")
print(f"RxNorm DB: {DB_PATH}")
print("Commands:")
print("  /rx <term>       inspect local RxNorm matches")
print("  /use-rx <term>   retrieve bounded RxNorm knowledge into model context")
print("  /clear-rx        remove retrieved RxNorm context")
print("  /show-rx         show active retrieved terms")
print("  /reset           reset conversation; retain retrieved RxNorm")
print("  /exit\n")

while True:
    try:
        text = input("You: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nExiting.")
        break

    if not text:
        continue

    if text.lower() in {"/exit", "exit", "quit"}:
        break

    if text.lower() == "/reset":
        reset()
        continue

    if text.lower() == "/clear-rx":
        rx_contexts.clear()
        print("Retrieved RxNorm context cleared.\n")
        continue

    if text.lower() == "/show-rx":
        if not rx_contexts:
            print("No active RxNorm retrievals.\n")
        else:
            print("Active RxNorm retrievals:")
            for ctx in rx_contexts:
                print(f"  - {ctx['query']}")
            print()
        continue

    if text.lower().startswith("/rx "):
        term = text[4:].strip()
        try:
            hits = search_rxnorm(term)
            if not hits:
                print("No RxNorm matches.\n")
            else:
                for h in hits:
                    print(f"{h['RXCUI']}\t{h['TTY']}\t{h['STR']}\t{h['SAB']}")
                print()
        except Exception as e:
            print(f"RxNorm error: {e}\n")
        continue

    if text.lower().startswith("/use-rx "):
        term = text[8:].strip()
        try:
            ctx = retrieve_rxnorm(term)
            if not ctx["concepts"]:
                print("No RxNorm concepts retrieved.\n")
            else:
                rx_contexts.append(ctx)
                print(f"Added bounded RxNorm context for: {term}")
                for c in ctx["concepts"]:
                    print(f"  RXCUI {c['RXCUI']} — {c['matched_name']} [{c['matched_type']}]")
                print()
        except Exception as e:
            print(f"RxNorm error: {e}\n")
        continue

    answer = ask(text)
    if answer is not None:
        print(f"\ngpt-oss: {answer}\n")
