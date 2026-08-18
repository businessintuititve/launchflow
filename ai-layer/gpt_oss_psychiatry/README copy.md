# Local gpt-oss + RxNorm Knowledge Layer

These files are tailored to the uploaded NLM package:

`RxNorm_full_prescribe_08032026.zip`

The archive contains:
- `RXNCONSO.RRF`
- `RXNREL.RRF`
- `RXNSAT.RRF`

## 1. Copy the scripts to your Mac

Put these three files on your Desktop:
- `rxnorm_import.py`
- `rxnorm_search.py`
- `gpt_lab_rxnorm.py`

Your original RxNorm ZIP can stay in `~/Downloads`.

## 2. Build the local SQLite database

Run:

```bash
python3 ~/Desktop/rxnorm_import.py \
  ~/Downloads/RxNorm_full_prescribe_08032026.zip \
  --db ~/rxnorm.db
```

This will take some time because the package contains hundreds of MB of RRF data.

It creates:

```text
~/rxnorm.db
```

No internet is required for the import.

## 3. Test the database without the LLM

```bash
python3 ~/Desktop/rxnorm_search.py ~/rxnorm.db sertraline
```

For more detail:

```bash
python3 ~/Desktop/rxnorm_search.py ~/rxnorm.db sertraline --details
```

Or machine-readable JSON:

```bash
python3 ~/Desktop/rxnorm_search.py ~/rxnorm.db sertraline --json
```

## 4. Run gpt-oss with controlled RxNorm retrieval

```bash
python3 ~/Desktop/gpt_lab_rxnorm.py
```

Inside the lab:

```text
/rx sertraline
```

searches RxNorm but does **not** give the results to gpt-oss.

```text
/use-rx sertraline
```

adds a small, bounded retrieval result to the active model context.

Then ask your question normally.

```text
/clear-rx
```

removes all retrieved RxNorm knowledge.

This creates a useful experimental separation:

1. naked gpt-oss
2. gpt-oss + reasoning policy
3. gpt-oss + reasoning policy + explicitly retrieved RxNorm knowledge

## Important limitation

RxNorm is primarily a normalized drug terminology/concept system. It should not be treated as a complete source for:
- prescribing recommendations
- current clinical guidelines
- efficacy claims
- contraindication logic
- comprehensive interaction checking
- patient-specific treatment recommendations

Those require additional authoritative evidence sources later.

## Why retrieval is explicit

The lab intentionally does **not** automatically query RxNorm for every prompt.

That lets you control whether a response came from:
- pretrained model knowledge,
- user-provided evidence,
- explicit RxNorm retrieval,
- or model inference.

That provenance boundary is useful for the experiment you are designing.
