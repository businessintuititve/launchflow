from __future__ import annotations

import argparse
import json

from evidence_tools import (
    build_evidence_table,
    research_medical_question,
)


def print_review(
    review: dict,
) -> None:
    print(
        "\n=== SEARCH ==="
    )
    print(
        review["search_query"]
    )

    print(
        "\n=== RETRIEVED ==="
    )
    print(
        f"{review['result_count']} PubMed record(s)"
    )
    print(
        "PMIDs:",
        ", ".join(
            review.get(
                "retrieved_pmids",
                [],
            )
        )
        or "None",
    )

    print(
        "\n=== CLASSIFICATION ==="
    )

    for key, value in review[
        "classification_summary"
    ].items():
        print(
            f"{key}: {value}"
        )

    print(
        "\n=== EVIDENCE STATEMENT ==="
    )
    print(
        review["evidence_statement"]
    )

    print(
        "\n=== EVIDENCE TABLE ==="
    )

    for item in build_evidence_table(
        review
    ):
        print(
            f"\nPMID {item['pmid']} | "
            f"{item['classification']}\n"
            f"{item['title']}\n"
            f"Reason: {item['reason']}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Grounded medical literature review using "
            "PubMed retrieval followed by constrained "
            "local GPT-OSS classification."
        )
    )

    parser.add_argument(
        "--question",
        required=True,
        help="Research question.",
    )

    parser.add_argument(
        "--query",
        required=True,
        help="PubMed Boolean query.",
    )

    parser.add_argument(
        "--max-results",
        type=int,
        default=10,
    )

    parser.add_argument(
        "--json-output",
        help=(
            "Optional path for the complete review JSON."
        ),
    )

    args = parser.parse_args()

    review = research_medical_question(
        question=args.question,
        pubmed_query=args.query,
        max_results=args.max_results,
    )

    print_review(
        review
    )

    if args.json_output:
        with open(
            args.json_output,
            "w",
            encoding="utf-8",
        ) as handle:
            json.dump(
                review,
                handle,
                indent=2,
                ensure_ascii=False,
            )

        print(
            f"\nSaved: {args.json_output}"
        )


if __name__ == "__main__":
    main()
