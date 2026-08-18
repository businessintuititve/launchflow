from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone

from .pubmed import PubMedClient
from .ollama_client import OllamaClient


EVIDENCE_CLASSES = [
    "DIRECT",
    "POTENTIALLY DIRECT — FULL TEXT REQUIRED",
    "INDIRECT",
    "NOT RELEVANT",
]


def run_pubmed_search(query: str, max_results: int = 25) -> dict:
    """
    Execute a PubMed search and retrieve normalized records.
    """
    client = PubMedClient()

    pmids = client.search(
        query,
        retmax=max_results,
    )

    records = client.fetch(pmids)

    return {
        "source_database": "pubmed",
        "search_query": query,
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "result_count": len(records),
        "records": records,
    }


def build_classification_prompt(
    research_question: str,
    record: dict,
) -> str:
    """
    Build a provenance-constrained prompt for gpt-oss.

    The model is explicitly prohibited from using pretrained memory
    as evidence.
    """

    return f"""
You are an evidence-classification component in a biomedical
literature review system.

RESEARCH QUESTION:

{research_question}

You may use ONLY the PubMed record supplied below.

Do NOT:
- use outside knowledge
- use model memory as evidence
- invent study details
- infer study design details not stated in the record
- infer medication exposure not stated in the record
- infer concurrent medication use
- infer causality
- provide clinical recommendations
- answer the overall medical question

Your task is ONLY to determine how directly this PubMed record
addresses the research question.


EVIDENCE CLASSES

DIRECT

The supplied record provides evidence for ALL of the following:

1. Human participants with ADHD
2. Amphetamine-based stimulant exposure
3. SSRI exposure status
4. A comparison involving:
   - SSRI exposure versus non-exposure
   OR
   - longitudinal change in SSRI exposure
5. A therapeutic or functional stimulant-response outcome


POTENTIALLY DIRECT — FULL TEXT REQUIRED

The record appears capable of meeting the DIRECT criteria,
but the abstract or metadata does not contain enough information
to verify all five requirements.


INDIRECT

The record is relevant to the research question but does not
directly test it.

Examples may include:

- animal studies
- healthy-volunteer experiments
- pharmacokinetic studies without therapeutic ADHD outcomes
- ADHD stimulant studies without an SSRI comparison
- SSRI studies without amphetamine exposure
- safety-only studies
- mechanistic studies
- case reports without a relevant comparison


NOT RELEVANT

The record does not materially inform the research question.


IMPORTANT LOGIC RULES

The presence of both an SSRI name and an amphetamine name
does NOT establish concurrent exposure.

The use of one medication for one disorder and another medication
for a different disorder does NOT establish an interaction study.

Sequential medication use does NOT automatically establish
a valid comparator.

Pharmacokinetic evidence is not automatically therapeutic evidence.

Animal evidence is not human clinical evidence.

Healthy-volunteer evidence is not ADHD therapeutic-response evidence.

If information needed for classification is absent,
do not fill the gap yourself.


PUBMED RECORD

PMID:
{record.get("pmid", "")}

PMCID:
{record.get("pmcid", "")}

DOI:
{record.get("doi", "")}

TITLE:
{record.get("title", "")}

JOURNAL:
{record.get("journal", "")}

PUBLICATION TYPES:
{json.dumps(record.get("publication_types", []), ensure_ascii=False)}

MESH TERMS:
{json.dumps(record.get("mesh_terms", []), ensure_ascii=False)}

ABSTRACT:
{record.get("abstract", "")}


OUTPUT

Return valid JSON only.

Use exactly this structure:

{{
  "classification": "DIRECT | POTENTIALLY DIRECT — FULL TEXT REQUIRED | INDIRECT | NOT RELEVANT",
  "reason": "brief explanation grounded only in the supplied PubMed record",
  "criteria": {{
    "human_adhd_population": true,
    "amphetamine_exposure": true,
    "ssri_exposure_status": true,
    "ssri_comparator_or_longitudinal_change": false,
    "therapeutic_or_functional_outcome": true
  }},
  "missing_information": [],
  "requires_full_text": false
}}

For criterion values:

- true = explicitly supported
- false = explicitly absent or incompatible
- null = cannot be determined from this record

Do not output markdown.
Do not output commentary before or after the JSON.
""".strip()


def classify_record(
    research_question: str,
    record: dict,
    ollama: OllamaClient,
) -> dict:
    """
    Classify one PubMed record with the local Ollama model.
    """

    prompt = build_classification_prompt(
        research_question,
        record,
    )

    raw_response = ollama.generate(prompt).strip()

    try:
        classification = json.loads(raw_response)

    except json.JSONDecodeError:
        classification = {
            "classification": "UNPARSEABLE MODEL OUTPUT",
            "reason": (
                "The local model did not return valid JSON. "
                "Raw output has been preserved."
            ),
            "criteria": {},
            "missing_information": [],
            "requires_full_text": False,
            "raw_model_output": raw_response,
        }

    return classification


def classify_records(
    research_question: str,
    records: list[dict],
) -> list[dict]:
    """
    Classify every retrieved PubMed record.
    """

    ollama = OllamaClient()

    classified_records = []

    total = len(records)

    for index, record in enumerate(records, start=1):

        print(
            f"Classifying {index}/{total}: "
            f"PMID {record.get('pmid', '')}",
            flush=True,
        )

        classification = classify_record(
            research_question,
            record,
            ollama,
        )

        classified_records.append(
            {
                **record,
                "evidence_assessment": classification,
            }
        )

    return classified_records


def summarize_classifications(
    records: list[dict],
) -> dict:
    """
    Count evidence classifications.
    """

    counts = {
        "DIRECT": 0,
        "POTENTIALLY DIRECT — FULL TEXT REQUIRED": 0,
        "INDIRECT": 0,
        "NOT RELEVANT": 0,
        "UNPARSEABLE MODEL OUTPUT": 0,
    }

    for record in records:

        assessment = record.get(
            "evidence_assessment",
            {},
        )

        classification = assessment.get(
            "classification",
            "UNPARSEABLE MODEL OUTPUT",
        )

        if classification not in counts:
            counts[classification] = 0

        counts[classification] += 1

    return counts


def run_evidence_review(
    research_question: str,
    pubmed_query: str,
    max_results: int = 25,
) -> dict:
    """
    Complete pipeline:

    PubMed search
        ->
    record retrieval
        ->
    local gpt-oss classification
        ->
    evidence summary
    """

    search_result = run_pubmed_search(
        pubmed_query,
        max_results,
    )

    records = search_result["records"]

    classified_records = classify_records(
        research_question,
        records,
    )

    summary = summarize_classifications(
        classified_records,
    )

    direct_count = summary.get(
        "DIRECT",
        0,
    )

    potential_count = summary.get(
        "POTENTIALLY DIRECT — FULL TEXT REQUIRED",
        0,
    )

    if direct_count == 0:
        evidence_statement = (
            "No direct evidence identified by this search."
        )
    else:
        evidence_statement = (
            f"{direct_count} direct evidence record(s) "
            "identified by this search."
        )

    return {
        "research_question": research_question,
        "source_database": "pubmed",
        "search_query": pubmed_query,
        "retrieved_at": search_result["retrieved_at"],
        "result_count": len(classified_records),
        "classification_summary": summary,
        "evidence_statement": evidence_statement,
        "full_text_followup_count": potential_count,
        "records": classified_records,
    }


def main():

    parser = argparse.ArgumentParser(
        description=(
            "Search PubMed and optionally classify retrieved "
            "records using a local Ollama model."
        )
    )

    parser.add_argument(
        "--query",
        required=True,
        help="PubMed Boolean search query.",
    )

    parser.add_argument(
        "--question",
        help=(
            "Research question used for evidence classification. "
            "If omitted, records are retrieved without LLM classification."
        ),
    )

    parser.add_argument(
        "--max-results",
        type=int,
        default=25,
    )

    parser.add_argument(
        "--output",
        help="Optional JSON output file.",
    )

    args = parser.parse_args()

    if args.question:

        result = run_evidence_review(
            research_question=args.question,
            pubmed_query=args.query,
            max_results=args.max_results,
        )

    else:

        result = run_pubmed_search(
            query=args.query,
            max_results=args.max_results,
        )

    serialized = json.dumps(
        result,
        indent=2,
        ensure_ascii=False,
    )

    if args.output:

        with open(
            args.output,
            "w",
            encoding="utf-8",
        ) as f:
            f.write(serialized)

        print(
            f"\nSaved evidence review to: {args.output}"
        )

    else:
        print("\n")
        print(serialized)


if __name__ == "__main__":
    main()
