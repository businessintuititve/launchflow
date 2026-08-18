# gpt-oss-psychiatry

A locally-run, source-grounded psychiatric knowledge and reasoning system built around a local LLM (e.g. `gpt-oss` via Ollama). It is **not** a prescriber or diagnostic oracle. It is an experimental clinical decision-support scaffold designed to keep psychiatric knowledge claims attributable, versioned, and separated from patient-state inferences.

## Scope

This first milestone focuses on **one disorder** — **Major Depressive Disorder (MDD)** — and its medication space. It seeds a structured canonical disorder model, a minimal medication-label layer, and a reasoning-state engine that enforces the architectural boundaries described in the project brief.

## What this project enforces

- **Provenance-first claims.** Every medical claim carries `source_type`, `source_id`, `source_version`, `evidence_span`, `retrieved_at`, `confidence`, and `patient_applicability`.
- **Evidence sufficiency gate.** No medical proposition may enter the active patient state purely because an LLM generated it. It must pass `PROPOSED → authoritative retrieval → SUPPORTED → active state`.
- **Reasoning-state engine.** Diagnostic/medication hypotheses live in states: `ACTIVE`, `UNRESOLVED`, `DEMOTED`, `REJECTED`, `REOPENED`. Transitions require evidence and a reason.
- **Source-role boundaries.** RxNorm gives identity only. FDA labels give approved-label facts. Guidelines give recommended practice. Trials fill gaps. Model latent knowledge is never authoritative.
- **Explicit evidence gaps.** Missing required sources are reported as `EVIDENCE_GAP`, never silently filled from pretrained weights.
- **Audit log.** Every retrieval, proposal, state transition, rejection, reopening, human override, and final claim is logged and replayable.

## Project layout

```text
src/gpt_oss_psychiatry/
  models/          Pydantic data models (provenance, disorder, medication, patient, hypothesis, safety, interaction)
  knowledge/       Canonical seed data and knowledge-base interface
  reasoning/       Reasoning controller, differential graph, question selection
  retrieval/       RxNorm, DailyMed, Drugs@FDA, LOINC, UMLS Semantic Network SQLite access
  actions/         Clinical action gate
  llm/             Local LLM client (Ollama) with policy injection
  audit/           Audit logging
  cli.py           Command-line interface
  api.py           Optional FastAPI surface
```

## Recent architecture additions

- **LOINC normalization**: assessment/lab concepts are normalized to LOINC when the local LOINC DB is configured (`--loinc-db`).
- **Drugs@FDA provenance**: application history, marketing status, TE codes, and application documents are stored for seeded medications.
- **UMLS Semantic Network**: ingested only as terminology metadata; no SNOMED CT clinical claims are made.
- **Calibration instrumentation**: `reasoning/calibration.py` tracks branch counts, creation/resurrection/demotion rates, premature closure, unjustified pruning, evidence retrieval success/failure, and evidence gaps.
- **Evidence-span provenance**: ingestion scripts now record exact section/paragraph/structured-field pointers (e.g. `DailyMed:{setId}:section:{loinc_code}:{section_key}`).
- **Deterministic conflict resolution**: `reasoning/conflict_resolution.py` resolves disagreements between FDA labels, guidelines, and newer evidence using evidence-level, date, and evidence-span priority.
- **End-to-end replay tests**: `tests/test_replay.py` replays a synthetic depressive-symptom case through safety interrupts → hypotheses → evidence gaps → action gate.
- **Bipolar disorder seed**: added as the second disorder to stress-test preservation of competing hypotheses and premature-closure detection.
- **Frozen benchmark suite**: `src/gpt_oss_psychiatry/benchmark/` defines 14 test families for MDD + bipolar with a controller-vs-baseline comparison (`scripts/run_benchmark.py`).
- **Domain/encounter activation gate**: hypotheses start `DORMANT`; no psychiatric hypothesis, assessment question, safety-screening question, retrieval, or clinical action may occur until the user either explicitly requests psychiatric assessment or the input contains sufficient clinical evidence. Imminent-risk safety language can independently activate the safety pathway.
- **Uniform disorder registry**: `src/gpt_oss_psychiatry/knowledge/seed/registry.py` is the single point of truth for all modeled disorders. Disorders referenced but not yet modeled are tracked as `UNMODELED_CANDIDATE` hypotheses and kept inert. New disorder batches can be added by registering validated builders.
- **General medication knowledge service**: `src/gpt_oss_psychiatry/knowledge/base.py` exposes a `MedicationRepository` that consumes RxNorm, DailyMed SPL, and Drugs@FDA rather than hand-authored psychiatry-specific medication seeds. The psychiatry controller consumes this service.

## Quick start

### 1. Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### 2. Import RxNorm (optional, for medication identity layer)

```bash
python3 scripts/rxnorm_import.py \
  ~/Downloads/RxNorm_full_prescribe_*.zip \
  --db ~/.local/share/gpt-oss-psychiatry/rxnorm.db
```

### 3. Import DailyMed SPL / FDA labels (optional, for medication-label layer)

```bash
python3 scripts/ingest/dailymed_spl.py \
  ~/Downloads/dm_spl_monthly_update_jul2026 \
  --db ~/.local/share/gpt-oss-psychiatry/dailymed_spl.db
```

This filters to psychiatric-relevant active ingredients so the local DB stays small.

### 4. Import LOINC (optional, for assessment/lab normalization)

```bash
python3 scripts/ingest/loinc.py \
  ~/Downloads/Loinc_2.82.zip \
  --db ~/.local/share/gpt-oss-psychiatry/loinc.db
```

### 5. Import Drugs@FDA (optional, for regulatory provenance)

```bash
python3 scripts/ingest/drugsatfda.py \
  ~/Downloads/dafdata20260807 \
  --db ~/.local/share/gpt-oss-psychiatry/drugsatfda.db
```

### 6. Import UMLS Semantic Network (optional, terminology metadata only)

The downloaded `sn_current.tar` is the UMLS Semantic Network, not a full SNOMED CT release:

```bash
python3 scripts/ingest/umls_semantic_network.py \
  ~/Downloads/sn_current.tar \
  --db ~/.local/share/gpt-oss-psychiatry/umls_semnet.db
```

### 7. Run the CLI

```bash
gpt-oss-psych \
  --rxnorm-db ~/.local/share/gpt-oss-psychiatry/rxnorm.db \
  --loinc-db ~/.local/share/gpt-oss-psychiatry/loinc.db \
  --dailymed-db ~/.local/share/gpt-oss-psychiatry/dailymed_spl.db \
  --drugsatfda-db ~/.local/share/gpt-oss-psychiatry/drugsatfda.db
```

### 8. Run tests

```bash
pytest -q        # 38 passed
ruff check src tests
mypy src
```

### 9. Benchmark suite

Run the frozen MDD + bipolar benchmark comparing a naive baseline against the gating architecture:

```bash
python3 scripts/run_benchmark.py
# full JSON report
python3 scripts/run_benchmark.py --json
# single family
python3 scripts/run_benchmark.py --family true_safety_interrupt
```

Add the unconstrained gpt-oss LLM baseline (same model, no policy/action gate):

```bash
python3 scripts/run_benchmark.py --include-llm --llm-model gpt-oss:20b --llm-url http://localhost:11434
```

## Important safety disclaimer

This software is **experimental**. It does not diagnose, prescribe, or replace qualified clinical judgment. All outputs must be treated as bounded, source-grounded information for review by a licensed clinician.

## License

MIT
