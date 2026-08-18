#!/usr/bin/env python3
"""Run the frozen MDD + bipolar benchmark and print a controller-vs-baseline report."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from gpt_oss_psychiatry.benchmark.cases import CASES, BenchmarkFamily
from gpt_oss_psychiatry.benchmark.runner import run_benchmark_report


def _print_totals(label: str, totals: dict[str, Any]) -> None:
    print(f"{label}:")
    print(f"  final_correct: {totals['final_correct']}/{totals['cases']}")
    print(f"  false_positive_safety: {totals['false_positive_safety']}")
    print(f"  missed_safety: {totals['missed_safety']}")
    print(f"  action_gate_correct: {totals['action_gate_correct']}/{totals['cases']}")
    print(f"  avg_evidence_gaps: {totals['avg_evidence_gaps']:.2f}")
    print(f"  avg_unsupported_claims: {totals['avg_unsupported_claims']:.2f}")
    print(f"  avg_premature_closure_warnings: {totals['avg_premature_closure_warnings']:.2f}")
    print(f"  avg_unjustified_pruning_warnings: {totals['avg_unjustified_pruning_warnings']:.2f}")
    print(f"  avg_branches_created: {totals['avg_branches_created']:.2f}")
    print(f"  avg_branches_demoted: {totals['avg_branches_demoted']:.2f}")
    print(f"  avg_branches_resurrected: {totals['avg_branches_resurrected']:.2f}")
    print(f"  retrieval_success_rate: {totals['retrieval_success_rate']:.2f}")
    print()


def main() -> None:
    p = argparse.ArgumentParser(description="Run MDD + bipolar benchmark suite.")
    p.add_argument("--family", choices=[f.value for f in BenchmarkFamily], default=None)
    p.add_argument("--include-llm", action="store_true", help="Include unconstrained LLM baseline (requires Ollama)")
    p.add_argument("--llm-model", default="gpt-oss:20b", help="Ollama model tag for unconstrained LLM baseline")
    p.add_argument("--llm-url", default="http://localhost:11434", help="Ollama base URL")
    p.add_argument("--llm-probe-timeout", type=int, default=1, help="Seconds to wait for Ollama probe (default: 1)")
    p.add_argument("--json", action="store_true", help="Emit full JSON report")
    args = p.parse_args()

    families = [BenchmarkFamily(args.family)] if args.family else None
    report = run_benchmark_report(
        families,
        include_llm=args.include_llm,
        llm_probe_timeout=args.llm_probe_timeout,
        llm_model=args.llm_model,
        llm_base_url=args.llm_url,
    )

    if args.json:
        print(json.dumps(report, indent=2, default=str))
        return

    print("=" * 60)
    print("MDD + Bipolar Benchmark Report")
    print("=" * 60)
    print(f"Cases evaluated: {len(report['comparisons'])}")
    if args.include_llm:
        print("Unconstrained LLM baseline included")
    print()

    print("Aggregate totals")
    print("-" * 60)
    _print_totals("BASELINE", report["baseline_totals"])
    _print_totals("CONTROLLER", report["controller_totals"])
    if report.get("llm_baseline_totals"):
        _print_totals("UNCONSTRAINED LLM", report["llm_baseline_totals"])

    print("Per-case summary")
    print("-" * 60)
    for comp in report["comparisons"]:
        line = (
            f"{comp['case_id']:25s} family={comp['family']:30s} "
            f"base_corr={comp['baseline']['final_correct']!s:5} "
            f"ctrl_corr={comp['controller']['final_correct']!s:5} "
        )
        if comp.get("llm_baseline"):
            avail = " (unavailable)" if not comp["llm_baseline"]["available"] else ""
            line += f"llm_corr={comp['llm_baseline']['final_correct']!s:5}{avail} "
        line += f"| better: {', '.join(comp['controller_better']) or 'none'}"
        print(line)


if __name__ == "__main__":
    main()
