# API Reference

This file documents the API calls used by the starter project.

## 1. PubMed / NCBI E-utilities

Base:

```text
https://eutils.ncbi.nlm.nih.gov/entrez/eutils/
```

### ESearch

Search PubMed and return PMIDs.

```http
GET https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi
```

Parameters used:

```text
db=pubmed
term=<PubMed Boolean query>
retmode=json
retmax=<number>
tool=<application name>
email=<maintainer email>
api_key=<optional NCBI API key>
```

Example:

```bash
curl -G \
  "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi" \
  --data-urlencode "db=pubmed" \
  --data-urlencode 'term=lisdexamfetamine AND fluoxetine' \
  --data-urlencode "retmode=json" \
  --data-urlencode "retmax=20" \
  --data-urlencode "tool=medical_evidence_engine" \
  --data-urlencode "email=you@example.com"
```

### EFetch

Retrieve actual PubMed records for PMIDs.

```http
GET https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi
```

Parameters:

```text
db=pubmed
id=<comma-separated PMID list>
retmode=xml
tool=<application name>
email=<maintainer email>
api_key=<optional>
```

Example:

```bash
curl -G \
  "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi" \
  --data-urlencode "db=pubmed" \
  --data-urlencode "id=23193287" \
  --data-urlencode "retmode=xml" \
  --data-urlencode "tool=medical_evidence_engine" \
  --data-urlencode "email=you@example.com"
```

For large UID lists, batch requests. NCBI documentation recommends POST for large lists and very long search queries.

---

## 2. PMC ID Converter

Base:

```text
https://pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles/
```

Convert PMID, PMCID, DOI, or MID.

Example:

```bash
curl -G \
  "https://pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles/" \
  --data-urlencode "ids=23193287" \
  --data-urlencode "format=json" \
  --data-urlencode "tool=medical_evidence_engine" \
  --data-urlencode "email=you@example.com"
```

Up to 200 same-type IDs may be sent per call.

---

## 3. PMC BioC full text

Base pattern:

```text
https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_[format]/[ID]/[encoding]
```

Parameters are encoded in the path:

```text
format = xml | json
ID = PMID | PMCID
encoding = unicode | ascii
```

Example:

```bash
curl \
  "https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_json/PMC1790863/unicode"
```

Important: BioC full text covers eligible PMC Open Access / author manuscript content, not every PMC article.

---

## 4. PubChem PUG REST

General URL structure:

```text
https://pubchem.ncbi.nlm.nih.gov/rest/pug/<input>/<operation>/<output>
```

### Resolve a compound by name to CID

```bash
curl \
  "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/fluoxetine/cids/JSON"
```

### Retrieve synonyms

```bash
curl \
  "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/fluoxetine/synonyms/JSON"
```

### Retrieve properties

```bash
curl \
  "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/fluoxetine/property/MolecularFormula,MolecularWeight,InChIKey,CanonicalSMILES/JSON"
```

### Retrieve PubMed cross-references

```bash
curl \
  "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/fluoxetine/xrefs/PubMedID/JSON"
```

PubChem asks clients not to exceed 5 requests/second.

---

## 5. Local Ollama

The Ollama integration is kept separate from NIH retrieval. The default project configuration assumes:

```text
http://localhost:11434
```

The local model should receive retrieved evidence rather than being asked to invent citations from memory.
