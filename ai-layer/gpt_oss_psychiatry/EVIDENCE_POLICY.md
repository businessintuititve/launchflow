# Evidence Integrity Policy

## Purpose

This project separates biomedical evidence retrieval from language-model
reasoning.

The local model is an analyst, not a bibliographic authority.

## Hard rules

1. No study may be presented as evidence unless it was retrieved from the
   configured evidence source.
2. PMIDs, PMCIDs, DOIs, journal names, titles, and bibliographic identity must
   originate from the retrieval layer, not from model generation.
3. A model may classify or extract information from a retrieved record.
4. A model may not invent missing methods, sample sizes, effect sizes,
   confidence intervals, p-values, comparators, exposures, or outcomes.
5. Two medications appearing in one paper does not establish concurrent use.
6. Animal evidence cannot be labeled direct human clinical evidence.
7. Healthy-volunteer evidence cannot be labeled direct ADHD therapeutic
   evidence.
8. Pharmacokinetic evidence cannot automatically be substituted for
   therapeutic response.
9. No DIRECT records means:
   "No DIRECT evidence identified in the retrieved records."
   It does not mean:
   "The effect does not exist."
10. Ordinary `ollama run gpt-oss:20b` is not an evidence-grounded research
    interface. Use `research_chat.py` for literature questions.

## Evidence classes

### DIRECT
All required population, exposure, comparator/change, and therapeutic outcome
criteria are explicitly supported.

### POTENTIALLY DIRECT — FULL TEXT REQUIRED
The abstract may satisfy the question, but full text is required to verify.

### INDIRECT
Related mechanistic, pharmacokinetic, safety, animal, healthy-volunteer, or
partial clinical evidence.

### NOT RELEVANT
Does not materially address the research question.
