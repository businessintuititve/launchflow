# Evidence Review Protocol

## Core research question

Does chronic SSRI exposure modify therapeutic response to amphetamine-based treatment in humans with ADHD?

This protocol does **not** assume the answer.

## Search domains

### Stimulant terms

- lisdexamfetamine
- dextroamphetamine
- mixed amphetamine salts
- amphetamine
- psychostimulants

### SSRI terms

- fluoxetine
- sertraline
- escitalopram
- citalopram
- paroxetine
- selective serotonin reuptake inhibitors

### Therapeutic outcomes

- ADHD symptom response
- attention
- vigilance
- alertness
- executive function
- functional improvement
- motivation
- reward processing
- effort allocation
- responder status
- Clinical Global Impression
- ADHD Rating Scale
- CAARS
- dose requirements
- loss of efficacy
- treatment failure
- subjective drug effect

## Evidence hierarchy

### DIRECT

All five conditions are supported by the retrieved record/full text:

1. Human ADHD population
2. Amphetamine-based stimulant exposure
3. SSRI exposure status
4. SSRI exposure comparator or longitudinal exposure change
5. Therapeutic/functional stimulant-response outcome

### POTENTIALLY DIRECT — FULL TEXT REQUIRED

The abstract is compatible with direct evidence but lacks enough detail to verify all five conditions.

### INDIRECT

Relevant to mechanism, PK, safety, or treatment context but does not directly test the clinical question.

Examples:

- healthy-human pharmacokinetics
- animal amphetamine + SSRI experiments
- human ADHD stimulant studies without SSRI comparison
- SSRI studies without amphetamine exposure
- PK-only interactions without therapeutic outcome

### NOT RELEVANT

Does not materially inform the specified question.

## Required provenance fields

```json
{
  "source_database": "pubmed",
  "search_query": "",
  "pmid": "",
  "pmcid": "",
  "doi": "",
  "title": "",
  "publication_type": [],
  "retrieved_at": "",
  "evidence_class": "",
  "claim": "",
  "supporting_text": "",
  "source_section": ""
}
```

## Guardrails

- Do not infer causality from observational association.
- Do not substitute animal evidence for human clinical evidence.
- Do not substitute healthy-volunteer PK evidence for therapeutic response in ADHD.
- Do not equate unchanged/increased drug exposure with unchanged/increased therapeutic benefit.
- Do not convert absence of retrieved direct evidence into evidence that an effect does not exist.
- Do not use model-memory citations as evidence.
- Record null searches and exact Boolean queries.

## Suggested first-pass query

```text
(
  lisdexamfetamine[Title/Abstract]
  OR dextroamphetamine[Title/Abstract]
  OR "mixed amphetamine salts"[Title/Abstract]
  OR amphetamine[Title/Abstract]
)
AND
(
  fluoxetine[Title/Abstract]
  OR sertraline[Title/Abstract]
  OR escitalopram[Title/Abstract]
  OR citalopram[Title/Abstract]
  OR paroxetine[Title/Abstract]
  OR "selective serotonin reuptake inhibitor"[Title/Abstract]
)
AND
(
  ADHD[Title/Abstract]
  OR "attention deficit hyperactivity disorder"[Title/Abstract]
)
```

Do not add outcome terms to the first pass if doing so risks reducing recall. Apply outcome classification after retrieval, then run narrower follow-up searches.
