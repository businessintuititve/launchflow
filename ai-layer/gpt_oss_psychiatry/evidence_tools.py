from __future__ import annotations

import json
from collections import Counter
from typing import Any

from medical_evidence.research import run_evidence_review
from medical_evidence.ollama_client import OllamaClient


VALID_CLASSES = {
    "DIRECT",
    "POTENTIALLY DIRECT — FULL TEXT REQUIRED",
    "INDIRECT",
    "NOT RELEVANT",
    "CLASSIFICATION ERROR",
}


def _classification_prompt(
    question: str,
    record: dict[str, Any],
) -> str:
    """
    Build a record-bounded evidence-classification prompt.

    The model is not permitted to use pretrained memory as evidence.
    """
    return f"""
You are an evidence-screening component.

RESEARCH QUESTION:
{question}

SOURCE RULE:
Use ONLY the PubMed record supplied below.

PROHIBITED:
- model-memory citations
- invented PMIDs, PMCIDs, DOIs, authors, journals, trials, sample sizes,
  effect sizes, confidence intervals, p-values, comparators, or study details
- outside medical knowledge as evidence
- filling in missing methods
- assuming concurrent medication exposure because two drug names appear
- answering the overall research question
- treatment recommendations

CLASSIFY AS EXACTLY ONE:

DIRECT
All five criteria are explicitly supported:
1. Human participants with ADHD
2. Amphetamine-based stimulant exposure
3. SSRI exposure status
4. SSRI exposure versus non-exposure, OR longitudinal change in SSRI exposure
5. Therapeutic or functional stimulant-response outcome

POTENTIALLY DIRECT — FULL TEXT REQUIRED
The abstract could satisfy DIRECT criteria, but necessary details are absent.

INDIRECT
Relevant to mechanism, pharmacology, safety, treatment context, or one portion
of the question, but does not directly test it.

NOT RELEVANT
Does not materially address the question.

IMPORTANT:
Two drug names appearing in one article does NOT establish concomitant use.
Sequential treatment does NOT automatically establish a comparator.
Animal evidence is not direct human clinical evidence.
Healthy-volunteer evidence is not direct ADHD therapeutic-response evidence.
Pharmacokinetic evidence is not automatically therapeutic-response evidence.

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

Return only the structured classification requested by the schema.
""".strip()


def _short_classification_prompt(
    question: str,
    record: dict[str, Any],
) -> str:
    """
    Short fallback prompt used only if the first classification call errors.
    """
    return f"""
Classify this PubMed record for the research question below.

QUESTION:
{question}

Use ONLY this PubMed record.

DIRECT requires all five:
1. human ADHD population
2. amphetamine-based stimulant exposure
3. SSRI exposure status
4. SSRI vs non-SSRI comparison or longitudinal SSRI change
5. therapeutic/functional stimulant-response outcome

Otherwise classify:
POTENTIALLY DIRECT — FULL TEXT REQUIRED
INDIRECT
NOT RELEVANT

Do not invent missing information.

PMID: {record.get("pmid", "")}
TITLE: {record.get("title", "")}
ABSTRACT:
{record.get("abstract", "")}
""".strip()


def _validate_assessment(
    assessment: dict[str, Any],
) -> dict[str, Any]:
    label = assessment.get("classification")

    if label not in VALID_CLASSES:
        raise ValueError(
            f"Invalid evidence classification: {label!r}"
        )

    if label == "CLASSIFICATION ERROR":
        return assessment

    if not isinstance(
        assessment.get("reason"),
        str,
    ):
        raise ValueError(
            "Assessment reason must be a string."
        )

    assessment.setdefault(
        "criteria",
        {},
    )
    assessment.setdefault(
        "missing_information",
        [],
    )
    assessment.setdefault(
        "requires_full_text",
        False,
    )

    return assessment


def classify_record(
    question: str,
    record: dict[str, Any],
    ollama: OllamaClient,
) -> dict[str, Any]:
    """
    Classify one PubMed record.

    One failed model response does NOT abort the entire literature review.
    """
    pmid = record.get(
        "pmid",
        "",
    )

    print(
        f"Sending PMID {pmid} to Ollama...",
        flush=True,
    )

    try:
        assessment = ollama.generate_json(
            _classification_prompt(
                question,
                record,
            ),
            num_predict=900,
        )

    except Exception as first_error:
        print(
            f"First classification attempt failed for PMID {pmid}: "
            f"{first_error}",
            flush=True,
        )
        print(
            f"Retrying PMID {pmid} with shorter prompt...",
            flush=True,
        )

        try:
            assessment = ollama.generate_json(
                _short_classification_prompt(
                    question,
                    record,
                ),
                num_predict=900,
            )

        except Exception as second_error:
            assessment = {
                "classification": "CLASSIFICATION ERROR",
                "reason": (
                    "Ollama failed to return a valid structured "
                    "classification after two attempts."
                ),
                "criteria": {},
                "missing_information": [],
                "requires_full_text": False,
                "error": str(second_error),
            }

    assessment = _validate_assessment(
        assessment,
    )

    print(
        f"Finished PMID {pmid}: "
        f"{assessment['classification']}",
        flush=True,
    )

    return {
        **record,
        "evidence_assessment": assessment,
    }


def research_medical_question(
    question: str,
    pubmed_query: str,
    max_results: int = 25,
) -> dict[str, Any]:
    """
    Grounded evidence-review pipeline:

    PubMed retrieval
        ->
    constrained local classification
        ->
    provenance-safe evidence summary
    """

    retrieved = run_evidence_review(
        research_question=question,
        pubmed_query=pubmed_query,
        max_results=max_results,
    )

    ollama = OllamaClient()

    classified_records = []

    for record in retrieved["records"]:
        classified_records.append(
            classify_record(
                question,
                record,
                ollama,
            )
        )

    counts = Counter(
        record["evidence_assessment"]["classification"]
        for record in classified_records
    )

    summary = {
        label: counts.get(label, 0)
        for label in (
            "DIRECT",
            "POTENTIALLY DIRECT — FULL TEXT REQUIRED",
            "INDIRECT",
            "NOT RELEVANT",
            "CLASSIFICATION ERROR",
        )
    }

    direct_count = summary[
        "DIRECT"
    ]

    if direct_count:
        evidence_statement = (
            f"{direct_count} DIRECT record(s) identified "
            "in this PubMed search."
        )
    else:
        evidence_statement = (
            "No DIRECT evidence identified in the retrieved "
            "PubMed records."
        )

    return {
        "research_question": question,
        "source_database": retrieved[
            "source_database"
        ],
        "search_query": retrieved[
            "search_query"
        ],
        "retrieved_at": retrieved[
            "retrieved_at"
        ],
        "result_count": len(
            classified_records
        ),
        "retrieved_pmids": retrieved.get(
            "retrieved_pmids",
            [],
        ),
        "classification_summary": summary,
        "evidence_statement": evidence_statement,
        "records": classified_records,
    }


def build_evidence_table(
    review: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Build a model-independent evidence table.

    Bibliographic identifiers come only from PubMed retrieval.
    """
    table = []

    for record in review["records"]:
        assessment = record[
            "evidence_assessment"
        ]

        table.append({
            "pmid": record.get(
                "pmid",
                "",
            ),
            "pmcid": record.get(
                "pmcid",
                "",
            ),
            "doi": record.get(
                "doi",
                "",
            ),
            "title": record.get(
                "title",
                "",
            ),
            "journal": record.get(
                "journal",
                "",
            ),
            "classification": assessment.get(
                "classification",
                "",
            ),
            "reason": assessment.get(
                "reason",
                "",
            ),
            "requires_full_text": assessment.get(
                "requires_full_text",
                False,
            ),
        })

    return table
