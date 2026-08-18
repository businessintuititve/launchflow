# Medical Evidence Engine

A local-first biomedical evidence retrieval starter project designed to connect a local LLM (for example, gpt-oss through Ollama) to authoritative NCBI/NIH data sources.

## What this project does

The pipeline is intentionally split into retrieval and reasoning:

1. A research question is converted into neutral search terms.
2. PubMed is searched using NCBI E-utilities.
3. PubMed records are retrieved by PMID.
4. PMC identifiers are resolved when available.
5. Full text is retrieved from PMC only through supported automated services.
6. PubChem enriches medication names with chemical identifiers, synonyms, properties, and PubMed cross-references.
7. The local LLM classifies evidence only after retrieval.

The LLM is **not** treated as the source of biomedical facts.

## Architecture

```text
Research question
      |
      v
Local LLM / query generator
      |
      v
PubMed ESearch
      |
      v
PMID list
      |
      v
PubMed EFetch
      |
      +-------------------+
      |                   |
      v                   v
PMC ID Converter       PubChem
      |               enrichment
      v
PMC BioC full text
      |
      v
Evidence classifier
      |
      +--> DIRECT
      +--> POTENTIALLY DIRECT — FULL TEXT REQUIRED
      +--> INDIRECT
      +--> NOT RELEVANT
```

## Installation

```bash
cd medical-evidence-engine

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt

cp .env.example .env
```

Edit `.env` and add your contact email. An NCBI API key is optional for low-volume use.

## Environment

```dotenv
NCBI_TOOL=medical_evidence_engine
NCBI_EMAIL=you@example.com
NCBI_API_KEY=
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=gpt-oss:20b
```

NCBI asks programmatic E-utilities clients to identify the application with `tool` and the maintainer with `email`. An API key can be added for higher request rates.

## Quick PubMed test

```bash
python -m src.medical_evidence.research \
  --query '"lisdexamfetamine"[Title/Abstract] AND fluoxetine[Title/Abstract]' \
  --max-results 10
```

## Quick PubChem test

```bash
python -m src.medical_evidence.pubchem fluoxetine
```

## Quick PMC ID conversion test

```bash
python -m src.medical_evidence.pmc --pmid 23193287
```

## Example research workflow

```python
from src.medical_evidence.pubmed import PubMedClient
from src.medical_evidence.pmc import PMCClient
from src.medical_evidence.pubchem import PubChemClient

pubmed = PubMedClient()
pmc = PMCClient()
pubchem = PubChemClient()

query = (
    '("lisdexamfetamine"[Title/Abstract] OR "dextroamphetamine"[Title/Abstract]) '
    'AND ("fluoxetine"[Title/Abstract] OR "sertraline"[Title/Abstract])'
)

pmids = pubmed.search(query, retmax=50)
records = pubmed.fetch(pmids)

for record in records:
    print(record["pmid"], record["title"])

print(pubchem.resolve_name("fluoxetine"))
```

## Evidence classification rule

A paper should only be called **DIRECT** for the SSRI–amphetamine therapeutic-response question when the retrieved record supports all required elements:

1. Human participants with ADHD
2. Amphetamine-based stimulant exposure
3. SSRI exposure status
4. Comparator or longitudinal SSRI exposure change
5. Therapeutic or functional stimulant-response outcome

If the abstract does not contain enough information, use:

`POTENTIALLY DIRECT — FULL TEXT REQUIRED`

A zero-result search must be described as:

> No direct evidence identified by this search.

Never convert that statement into:

> The effect does not exist.

## Official source documentation

- NCBI Entrez Programming Utilities: https://www.ncbi.nlm.nih.gov/books/NBK25501/
- E-utilities parameter reference: https://www.ncbi.nlm.nih.gov/books/NBK25499/
- PMC developer services: https://pmc.ncbi.nlm.nih.gov/tools/developers/
- PMC ID Converter API: https://pmc.ncbi.nlm.nih.gov/tools/id-converter-api/
- PMC BioC API: https://www.ncbi.nlm.nih.gov/research/bionlp/APIs/BioC-PMC/
- PubChem PUG REST: https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest
