# Agent notes: gpt-oss-psychiatry

## Project purpose
Build a locally-run, medically conservative clinical decision-support scaffold for one psychiatric disorder (MDD) and its medication space. The overriding design principle is: **no medically consequential proposition may enter the active patient state solely because an LLM generated it**.

## Build / test commands

```bash
# Install
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Lint / typecheck
ruff check src tests
mypy src

# Test
pytest

# CLI
python3 -m gpt_oss_psychiatry.cli
```

## Ingestion pipeline

RxNorm import script lives at `scripts/rxnorm_import.py` and works from the NLM RxNorm Prescribable Content ZIP. Future sources (FDA labels, guidelines) should get their own deterministic ingestion scripts under `scripts/ingest/`, with schema validation and conflict detection.

## Safety rules for contributors

- Never seed invented prescribing guidance. If authoritative text is not available, leave the field as `EVIDENCE_GAP`.
- Always attach provenance to medical claims.
- Distinguish established mechanism from hypothesized downstream effects.
- Distinguish screening instruments from diagnostic instruments.
- Keep patient-state inferences separate from literature facts.
- Any arithmetic (dose conversions, renal adjustments) must live in deterministic code, not LLM text.
