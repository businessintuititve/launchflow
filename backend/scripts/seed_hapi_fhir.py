#!/usr/bin/env python3
"""Seed the local HAPI FHIR R4 server with the SAME patients that Bahmni shows.

Why this exists
---------------
CareOS's relational view is launched from Bahmni's patient search. Those
patients live in OpenMRS and are identified by OpenMRS UUIDs. The CareOS
launcher passes that UUID straight through to
``/api/relational/chart/org/{hapiOrg}/{uuid}`` which reads it from the HAPI
FHIR server. If HAPI does not contain a ``Patient`` with that exact UUID the
chart comes back empty ("I click a patient, but there's no data").

This script therefore mirrors every OpenMRS/Bahmni patient into HAPI using the
*same logical id* (the OpenMRS UUID) and attaches a small, realistic, and
cross-linked clinical record to each one:

  - Conditions            (problem list)
  - MedicationRequests    linked to the condition they treat (reasonReference)
  - AllergyIntolerances   (some intentionally conflict with a med -> CareOS
                           auto-derives the drug/allergy conflict)
  - Observations          labs + vitals, linked to the encounter they came from
  - Encounter             one ambulatory visit that the labs hang off of

The HAPI in-memory H2 database is wiped whenever the container is recreated, so
this script is idempotent (client-assigned ids + HTTP PUT = upsert) and can be
re-run at any time to repopulate.

Usage
-----
    python3 backend/scripts/seed_hapi_fhir.py

Environment overrides
    HAPI_FHIR_BASE_URL   default http://localhost:8080/fhir   (host view of HAPI)
    CAREOS_API_URL       default http://localhost:8001        (host view of backend)
"""
from __future__ import annotations

import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

HAPI_BASE = os.getenv("HAPI_FHIR_BASE_URL", "http://localhost:8080/fhir").rstrip("/")
CAREOS_API = os.getenv("CAREOS_API_URL", "http://localhost:8001").rstrip("/")

# Fallback patient roster (used only if the OpenMRS picker is unreachable). These
# are the seeded Bahmni Standard demo UUIDs captured from the running system.
FALLBACK_PATIENTS = [
    {"id": "daaa4ac4-c5b6-4ec8-a857-0fa0a2ccd720", "name": "Emily Nguyen", "gender": "female", "birthDate": "1996-06-15"},
    {"id": "6a612f3c-4fa1-4993-a063-3fb97fe0d561", "name": "David Kim", "gender": "male", "birthDate": "2001-11-03"},
    {"id": "7048936d-4995-40a0-a82b-a8b85b91bdd7", "name": "Robert Reyes", "gender": "male", "birthDate": "1962-04-12"},
    {"id": "1e930673-e9ad-42fa-bb21-b460fe8bbb26", "name": "Maria Santos", "gender": "female", "birthDate": "1988-09-30"},
    {"id": "1e1d5b8b-25cb-4b3a-b0a0-9734314c3d6e", "name": "James Cooper", "gender": "male", "birthDate": "1975-01-20"},
    {"id": "a9c98f99-f482-490a-bc94-84ca2e118f36", "name": "Emily Nguyen", "gender": "female", "birthDate": "1994-03-15"},
    {"id": "cce7e53d-c097-4827-a266-2657212a9b2b", "name": "James Rodriguez", "gender": "male", "birthDate": "1982-07-22"},
    {"id": "1e9b028e-e1de-45eb-9f8a-fdb94ca97467", "name": "Sarah Chen", "gender": "female", "birthDate": "2001-11-08"},
    {"id": "ae016c5a-56cf-4387-b6ff-b401c8d9db0c", "name": "Michael Johnson", "gender": "male", "birthDate": "1975-05-30"},
    {"id": "cb9b22d7-4aff-4e01-ba9c-d42a6719e25d", "name": "Lisa Anderson", "gender": "female", "birthDate": "1988-09-12"},
    {"id": "419aad6b-c43b-4181-979b-3b08595fe907", "name": "Test Patient", "gender": "male", "birthDate": "1990-01-01"},
]

# Rotating clinical profiles. ``treats`` on a med is an index into the profile's
# own ``conditions`` list (turned into a Condition reasonReference at build time).
PROFILES = [
    {
        "label": "Diabetes + hypertension + CKD (penicillin drug allergy)",
        "conditions": [
            {"code": "44054006", "display": "Type 2 diabetes mellitus", "onset": "2019-04-10"},
            {"code": "38341003", "display": "Essential hypertension", "onset": "2018-08-21"},
            {"code": "55822004", "display": "Hyperlipidemia", "onset": "2018-05-14"},
            {"code": "431857002", "display": "Chronic kidney disease, stage 3", "onset": "2022-02-01"},
            {"code": "36971009", "display": "Acute sinusitis", "onset": "2026-07-05"},
        ],
        "meds": [
            {"code": "860975", "display": "Metformin 1000 MG Oral Tablet", "sig": "1 tablet PO twice daily with meals", "treats": 0},
            {"code": "274783", "display": "Insulin glargine 100 UNT/ML injection", "sig": "20 units subcutaneously at bedtime", "treats": 0},
            {"code": "314077", "display": "Lisinopril 20 MG Oral Tablet", "sig": "1 tablet PO once daily", "treats": 1},
            {"code": "197361", "display": "Amlodipine 5 MG Oral Tablet", "sig": "1 tablet PO once daily", "treats": 1},
            {"code": "617314", "display": "Atorvastatin 40 MG Oral Tablet", "sig": "1 tablet PO nightly", "treats": 2},
            {"code": "308182", "display": "Amoxicillin 500 MG Oral Capsule", "sig": "1 capsule PO three times daily x10 days", "treats": 4},
        ],
        "allergies": [
            {"code": "7980", "display": "Penicillin", "reaction": "Anaphylaxis", "crit": "high", "cat": "medication"},
            {"code": "91935009", "display": "Peanut", "reaction": "Anaphylaxis", "crit": "high", "cat": "food"},
            {"code": "111088007", "display": "Latex", "reaction": "Contact dermatitis", "crit": "low", "cat": "environment"},
        ],
        "labs": [
            {"code": "4548-4", "display": "Hemoglobin A1c", "value": 8.1, "unit": "%", "ucum": "%", "flag": "H", "vital": False},
            {"code": "2339-0", "display": "Glucose", "value": 172, "unit": "mg/dL", "ucum": "mg/dL", "flag": "H", "vital": False},
            {"code": "13457-7", "display": "LDL cholesterol (calc)", "value": 148, "unit": "mg/dL", "ucum": "mg/dL", "flag": "H", "vital": False},
            {"code": "48642-3", "display": "eGFR", "value": 52, "unit": "mL/min/1.73m2", "ucum": "mL/min/{1.73_m2}", "flag": "L", "vital": False},
            {"code": "2160-0", "display": "Creatinine", "value": 1.6, "unit": "mg/dL", "ucum": "mg/dL", "flag": "H", "vital": False},
            {"code": "6298-4", "display": "Potassium", "value": 4.6, "unit": "mmol/L", "ucum": "mmol/L", "flag": "", "vital": False},
            {"code": "8480-6", "display": "Systolic blood pressure", "value": 148, "unit": "mmHg", "ucum": "mm[Hg]", "flag": "H", "vital": True},
            {"code": "8462-4", "display": "Diastolic blood pressure", "value": 92, "unit": "mmHg", "ucum": "mm[Hg]", "flag": "", "vital": True},
        ],
        "encounter": {"reason": "Chronic disease management (diabetes, HTN, CKD)", "start": "2026-07-20T09:00:00Z", "end": "2026-07-20T09:35:00Z"},
    },
    {
        "label": "Asthma + COPD + GERD (NSAID/aspirin drug allergy)",
        "conditions": [
            {"code": "195967001", "display": "Asthma", "onset": "2010-02-01"},
            {"code": "13645005", "display": "Chronic obstructive pulmonary disease", "onset": "2019-03-10"},
            {"code": "235595009", "display": "Gastro-esophageal reflux disease", "onset": "2017-06-06"},
            {"code": "21897009", "display": "Generalized anxiety disorder", "onset": "2021-01-15"},
            {"code": "279039007", "display": "Chronic low back pain", "onset": "2020-09-01"},
        ],
        "meds": [
            {"code": "745752", "display": "Albuterol 90 MCG/ACTUAT inhaler", "sig": "2 puffs inhaled every 4-6 hours as needed", "treats": 0},
            {"code": "896188", "display": "Fluticasone/Salmeterol (Advair) 250/50", "sig": "1 inhalation twice daily", "treats": 1},
            {"code": "1552002", "display": "Tiotropium (Spiriva) 18 MCG inhaler", "sig": "1 inhalation once daily", "treats": 1},
            {"code": "198051", "display": "Omeprazole 20 MG Oral Capsule", "sig": "1 capsule PO before breakfast", "treats": 2},
            {"code": "312940", "display": "Sertraline 50 MG Oral Tablet", "sig": "1 tablet PO daily", "treats": 3},
            {"code": "197806", "display": "Ibuprofen 600 MG Oral Tablet", "sig": "1 tablet PO every 8 hours as needed for pain", "treats": 4},
        ],
        "allergies": [
            {"code": "293586001", "display": "Aspirin (NSAID)", "reaction": "Bronchospasm", "crit": "high", "cat": "medication"},
            {"code": "300913006", "display": "Shellfish", "reaction": "Hives", "crit": "low", "cat": "food"},
        ],
        "labs": [
            {"code": "19926-5", "display": "FEV1/FVC", "value": 62, "unit": "%", "ucum": "%", "flag": "L", "vital": False},
            {"code": "711-2", "display": "Eosinophil count", "value": 0.6, "unit": "10*9/L", "ucum": "10*9/L", "flag": "H", "vital": False},
            {"code": "2708-6", "display": "Oxygen saturation", "value": 93, "unit": "%", "ucum": "%", "flag": "L", "vital": True},
            {"code": "8867-4", "display": "Heart rate", "value": 92, "unit": "bpm", "ucum": "/min", "flag": "H", "vital": True},
            {"code": "9279-1", "display": "Respiratory rate", "value": 22, "unit": "/min", "ucum": "/min", "flag": "H", "vital": True},
            {"code": "55758-7", "display": "PHQ-9 total score", "value": 11, "unit": "{score}", "ucum": "{score}", "flag": "H", "vital": False},
        ],
        "encounter": {"reason": "Pulmonary + reflux follow-up", "start": "2026-06-11T14:00:00Z", "end": "2026-06-11T14:30:00Z"},
    },
    {
        "label": "CAD + hyperlipidemia + hypothyroid (sulfa drug allergy)",
        "conditions": [
            {"code": "53741008", "display": "Coronary artery disease", "onset": "2016-11-02"},
            {"code": "55822004", "display": "Hyperlipidemia", "onset": "2015-05-14"},
            {"code": "40930008", "display": "Hypothyroidism", "onset": "2014-11-30"},
            {"code": "44054006", "display": "Type 2 diabetes mellitus", "onset": "2019-01-01"},
            {"code": "195662009", "display": "Acute cystitis (UTI)", "onset": "2026-07-02"},
        ],
        "meds": [
            {"code": "243670", "display": "Aspirin 81 MG Oral Tablet", "sig": "1 tablet PO daily", "treats": 0},
            {"code": "866426", "display": "Metoprolol succinate 50 MG Oral Tablet", "sig": "1 tablet PO daily", "treats": 0},
            {"code": "617314", "display": "Atorvastatin 40 MG Oral Tablet", "sig": "1 tablet PO nightly", "treats": 1},
            {"code": "966224", "display": "Levothyroxine 75 MCG Oral Tablet", "sig": "1 tablet PO every morning", "treats": 2},
            {"code": "860975", "display": "Metformin 1000 MG Oral Tablet", "sig": "1 tablet PO twice daily", "treats": 3},
            {"code": "197319", "display": "Sulfamethoxazole/Trimethoprim (Bactrim) DS", "sig": "1 tablet PO twice daily x3 days", "treats": 4},
        ],
        "allergies": [
            {"code": "387406002", "display": "Sulfonamide (sulfa)", "reaction": "Difficulty breathing", "crit": "high", "cat": "medication"},
            {"code": "373543008", "display": "Codeine", "reaction": "Nausea and itching", "crit": "low", "cat": "medication"},
        ],
        "labs": [
            {"code": "2093-3", "display": "Total cholesterol", "value": 244, "unit": "mg/dL", "ucum": "mg/dL", "flag": "H", "vital": False},
            {"code": "2085-9", "display": "HDL cholesterol", "value": 34, "unit": "mg/dL", "ucum": "mg/dL", "flag": "L", "vital": False},
            {"code": "13457-7", "display": "LDL cholesterol (calc)", "value": 168, "unit": "mg/dL", "ucum": "mg/dL", "flag": "H", "vital": False},
            {"code": "3016-3", "display": "TSH", "value": 6.9, "unit": "mIU/L", "ucum": "m[IU]/L", "flag": "H", "vital": False},
            {"code": "4548-4", "display": "Hemoglobin A1c", "value": 7.4, "unit": "%", "ucum": "%", "flag": "H", "vital": False},
            {"code": "10839-9", "display": "Troponin I", "value": 0.01, "unit": "ng/mL", "ucum": "ng/mL", "flag": "", "vital": False},
            {"code": "8480-6", "display": "Systolic blood pressure", "value": 142, "unit": "mmHg", "ucum": "mm[Hg]", "flag": "H", "vital": True},
            {"code": "8462-4", "display": "Diastolic blood pressure", "value": 88, "unit": "mmHg", "ucum": "mm[Hg]", "flag": "", "vital": True},
        ],
        "encounter": {"reason": "Cardiology review + UTI", "start": "2026-07-02T10:15:00Z", "end": "2026-07-02T10:50:00Z"},
    },
    {
        "label": "Depression + migraine + hypertension (codeine drug allergy)",
        "conditions": [
            {"code": "370143000", "display": "Major depressive disorder", "onset": "2021-03-08"},
            {"code": "37796009", "display": "Migraine", "onset": "2016-04-04"},
            {"code": "38341003", "display": "Essential hypertension", "onset": "2019-08-21"},
            {"code": "414916001", "display": "Obesity", "onset": "2018-01-01"},
            {"code": "34713006", "display": "Vitamin D deficiency", "onset": "2023-02-02"},
        ],
        "meds": [
            {"code": "312941", "display": "Sertraline 100 MG Oral Tablet", "sig": "1 tablet PO daily", "treats": 0},
            {"code": "313782", "display": "Sumatriptan 50 MG Oral Tablet", "sig": "1 tablet PO at onset of migraine", "treats": 1},
            {"code": "979492", "display": "Losartan 50 MG Oral Tablet", "sig": "1 tablet PO daily", "treats": 2},
            {"code": "310798", "display": "Hydrochlorothiazide 25 MG Oral Tablet", "sig": "1 tablet PO each morning", "treats": 2},
            {"code": "993781", "display": "Acetaminophen/Codeine 300-30 (Tylenol #3)", "sig": "1 tablet PO every 6 hours as needed", "treats": 1},
            {"code": "900964", "display": "Cholecalciferol (Vit D3) 2000 UNT", "sig": "1 capsule PO daily", "treats": 4},
        ],
        "allergies": [
            {"code": "373543008", "display": "Codeine", "reaction": "Diffuse rash", "crit": "high", "cat": "medication"},
            {"code": "7980", "display": "Penicillin", "reaction": "Hives", "crit": "low", "cat": "medication"},
        ],
        "labs": [
            {"code": "55758-7", "display": "PHQ-9 total score", "value": 15, "unit": "{score}", "ucum": "{score}", "flag": "H", "vital": False},
            {"code": "39156-5", "display": "Body mass index", "value": 34.2, "unit": "kg/m2", "ucum": "kg/m2", "flag": "H", "vital": True},
            {"code": "29463-7", "display": "Body weight", "value": 98, "unit": "kg", "ucum": "kg", "flag": "", "vital": True},
            {"code": "8480-6", "display": "Systolic blood pressure", "value": 150, "unit": "mmHg", "ucum": "mm[Hg]", "flag": "H", "vital": True},
            {"code": "8462-4", "display": "Diastolic blood pressure", "value": 94, "unit": "mmHg", "ucum": "mm[Hg]", "flag": "H", "vital": True},
            {"code": "14635-7", "display": "25-hydroxyvitamin D", "value": 18, "unit": "ng/mL", "ucum": "ng/mL", "flag": "L", "vital": False},
        ],
        "encounter": {"reason": "Behavioral health + hypertension", "start": "2026-07-14T15:00:00Z", "end": "2026-07-14T15:40:00Z"},
    },
    {
        "label": "Rheumatoid arthritis + osteoporosis + anemia (NSAID drug allergy)",
        "conditions": [
            {"code": "69896004", "display": "Rheumatoid arthritis", "onset": "2017-07-07"},
            {"code": "64859006", "display": "Osteoporosis", "onset": "2020-10-10"},
            {"code": "38341003", "display": "Essential hypertension", "onset": "2019-06-06"},
            {"code": "87522002", "display": "Iron deficiency anemia", "onset": "2022-03-03"},
            {"code": "40930008", "display": "Hypothyroidism", "onset": "2015-01-01"},
        ],
        "meds": [
            {"code": "1156201", "display": "Methotrexate 15 MG weekly", "sig": "6 tablets (15 mg) PO once weekly", "treats": 0},
            {"code": "312615", "display": "Prednisone 5 MG Oral Tablet", "sig": "1 tablet PO each morning", "treats": 0},
            {"code": "197807", "display": "Ibuprofen 800 MG Oral Tablet", "sig": "1 tablet PO three times daily with food", "treats": 0},
            {"code": "904420", "display": "Alendronate 70 MG weekly", "sig": "1 tablet PO once weekly, fasting", "treats": 1},
            {"code": "314076", "display": "Lisinopril 10 MG Oral Tablet", "sig": "1 tablet PO once daily", "treats": 2},
            {"code": "313819", "display": "Ferrous sulfate 325 MG Oral Tablet", "sig": "1 tablet PO daily", "treats": 3},
            {"code": "966222", "display": "Levothyroxine 50 MCG Oral Tablet", "sig": "1 tablet PO every morning", "treats": 4},
        ],
        "allergies": [
            {"code": "293586001", "display": "Ibuprofen (NSAID)", "reaction": "Gastrointestinal bleed", "crit": "high", "cat": "medication"},
            {"code": "7980", "display": "Penicillin", "reaction": "Hives", "crit": "low", "cat": "medication"},
            {"code": "288328004", "display": "Bee venom", "reaction": "Anaphylaxis", "crit": "high", "cat": "environment"},
        ],
        "labs": [
            {"code": "718-7", "display": "Hemoglobin", "value": 10.2, "unit": "g/dL", "ucum": "g/dL", "flag": "L", "vital": False},
            {"code": "2276-4", "display": "Ferritin", "value": 8, "unit": "ng/mL", "ucum": "ng/mL", "flag": "L", "vital": False},
            {"code": "4537-7", "display": "ESR", "value": 42, "unit": "mm/h", "ucum": "mm/h", "flag": "H", "vital": False},
            {"code": "1988-5", "display": "C-reactive protein", "value": 18, "unit": "mg/L", "ucum": "mg/L", "flag": "H", "vital": False},
            {"code": "11572-5", "display": "Rheumatoid factor", "value": 64, "unit": "IU/mL", "ucum": "[IU]/mL", "flag": "H", "vital": False},
            {"code": "3016-3", "display": "TSH", "value": 5.4, "unit": "mIU/L", "ucum": "m[IU]/L", "flag": "H", "vital": False},
            {"code": "8480-6", "display": "Systolic blood pressure", "value": 138, "unit": "mmHg", "ucum": "mm[Hg]", "flag": "H", "vital": True},
        ],
        "encounter": {"reason": "Rheumatology follow-up", "start": "2026-05-28T13:00:00Z", "end": "2026-05-28T13:35:00Z"},
    },
]


def _http_json(method: str, url: str, body: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Accept": "application/fhir+json"}
    if data is not None:
        headers["Content-Type"] = "application/fhir+json"
    req = Request(url, data=data, method=method, headers=headers)
    try:
        with urlopen(req, timeout=30) as resp:
            raw = resp.read().decode() or "{}"
            return resp.status, json.loads(raw)
    except HTTPError as exc:
        raw = exc.read().decode()[:400]
        return exc.code, {"error": raw}
    except URLError as exc:
        return 0, {"error": str(exc)}


def _split_name(full: str) -> tuple[list[str], str]:
    parts = (full or "").split()
    if not parts:
        return ["Unknown"], "Patient"
    if len(parts) == 1:
        return [parts[0]], parts[0]
    return parts[:-1], parts[-1]


def load_patients() -> list[dict]:
    """Prefer the live OpenMRS roster (via the CareOS backend); fall back to a
    captured snapshot so the script still works if OpenMRS is down."""
    code, orgs = _http_json("GET", f"{CAREOS_API}/api/organizations")
    if code == 200 and isinstance(orgs, list):
        openmrs = next((o for o in orgs if o.get("ehr_vendor") == "openmrs"), None)
        if openmrs:
            code, picker = _http_json(
                "GET", f"{CAREOS_API}/api/relational/org/{openmrs['id']}/patients?count=100"
            )
            patients = picker.get("patients") if isinstance(picker, dict) else None
            if code == 200 and patients:
                print(f"Loaded {len(patients)} patients from OpenMRS org "
                      f"{openmrs['id']} ({openmrs['name']}).")
                return patients
    print("OpenMRS picker unavailable — using the captured fallback roster.")
    return FALLBACK_PATIENTS


def build_resources(idx: int, patient: dict) -> list[tuple[str, str, dict]]:
    """Return a list of (resourceType, logical_id, resource) tuples to PUT."""
    pid = patient["id"]
    profile = PROFILES[idx % len(PROFILES)]
    given, family = _split_name(patient.get("name", ""))
    subject = {"reference": f"Patient/{pid}"}
    enc_id = f"{pid}-e0"
    enc_ref = {"reference": f"Encounter/{enc_id}"}
    out: list[tuple[str, str, dict]] = []

    out.append(("Patient", pid, {
        "resourceType": "Patient", "id": pid,
        "identifier": [{"system": "http://careos.test/mrn", "value": f"MRN{idx + 1:05d}"}],
        "name": [{"text": patient.get("name", "").strip(), "family": family, "given": given}],
        "gender": patient.get("gender") or "unknown",
        "birthDate": (patient.get("birthDate") or "")[:10],
        "address": [{"city": "Seattle", "state": "WA", "country": "US"}],
    }))

    for ci, cond in enumerate(profile["conditions"]):
        cid = f"{pid}-c{ci}"
        out.append(("Condition", cid, {
            "resourceType": "Condition", "id": cid,
            "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active"}]},
            "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "confirmed"}]},
            "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-category", "code": "problem-list-item"}]}],
            "code": {"coding": [{"system": "http://snomed.info/sct", "code": cond["code"], "display": cond["display"]}], "text": cond["display"]},
            "subject": subject,
            "onsetDateTime": cond["onset"],
        }))

    for mi, med in enumerate(profile["meds"]):
        mid = f"{pid}-m{mi}"
        res = {
            "resourceType": "MedicationRequest", "id": mid,
            "status": "active", "intent": "order",
            "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": med["code"], "display": med["display"]}], "text": med["display"]},
            "subject": subject,
            "authoredOn": profile["encounter"]["start"][:10],
            "dosageInstruction": [{"text": med["sig"]}],
        }
        treats = med.get("treats")
        if treats is not None and treats < len(profile["conditions"]):
            res["reasonReference"] = [{"reference": f"Condition/{pid}-c{treats}"}]
        out.append(("MedicationRequest", mid, res))

    for ai, alg in enumerate(profile["allergies"]):
        aid = f"{pid}-a{ai}"
        out.append(("AllergyIntolerance", aid, {
            "resourceType": "AllergyIntolerance", "id": aid,
            "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-clinical", "code": "active"}]},
            "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-verification", "code": "confirmed"}]},
            "type": "allergy", "category": [alg.get("cat", "medication")], "criticality": alg["crit"],
            "code": {"coding": [{"system": "http://snomed.info/sct", "code": alg["code"], "display": alg["display"]}], "text": alg["display"]},
            "patient": subject,
            "reaction": [{"manifestation": [{"text": alg["reaction"]}], "severity": "severe" if alg["crit"] == "high" else "mild"}],
        }))

    out.append(("Encounter", enc_id, {
        "resourceType": "Encounter", "id": enc_id,
        "status": "finished",
        "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "AMB", "display": "ambulatory"},
        "subject": subject,
        "reasonCode": [{"text": profile["encounter"]["reason"]}],
        "period": {"start": profile["encounter"]["start"], "end": profile["encounter"]["end"]},
    }))

    for li, lab in enumerate(profile["labs"]):
        oid = f"{pid}-o{li}"
        category = "vital-signs" if lab.get("vital") else "laboratory"
        res = {
            "resourceType": "Observation", "id": oid,
            "status": "final",
            "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": category}]}],
            "code": {"coding": [{"system": "http://loinc.org", "code": lab["code"], "display": lab["display"]}], "text": lab["display"]},
            "subject": subject,
            "encounter": enc_ref,
            "effectiveDateTime": profile["encounter"]["start"],
            "valueQuantity": {"value": lab["value"], "unit": lab["unit"], "system": "http://unitsofmeasure.org", "code": lab["ucum"]},
        }
        if lab.get("flag"):
            code = "H" if lab["flag"] == "H" else "L"
            display = "High" if code == "H" else "Low"
            res["interpretation"] = [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation", "code": code, "display": display}]}]
        out.append(("Observation", oid, res))

    return out


def main() -> int:
    code, meta = _http_json("GET", f"{HAPI_BASE}/metadata")
    if code != 200:
        print(f"ERROR: HAPI not reachable at {HAPI_BASE} ({code}: {meta.get('error')})")
        return 1
    print(f"HAPI reachable at {HAPI_BASE} ({meta.get('software', {}).get('name', 'HAPI')}).")

    patients = load_patients()
    total = 0
    failures = 0
    for idx, patient in enumerate(patients):
        resources = build_resources(idx, patient)
        for rtype, rid, body in resources:
            status, resp = _http_json("PUT", f"{HAPI_BASE}/{rtype}/{rid}", body)
            if status in (200, 201):
                total += 1
            else:
                failures += 1
                print(f"  ! {rtype}/{rid} -> {status} {resp.get('error', '')[:160]}")
        profile = PROFILES[idx % len(PROFILES)]
        print(f"[{idx + 1}/{len(patients)}] {patient.get('name'):<20} {patient['id']}  ({profile['label']})")

    print(f"\nSeeded {total} resources across {len(patients)} patients ({failures} failures).")

    # Verify the first patient resolves with a full chart via HAPI directly.
    if patients:
        pid = patients[0]["id"]
        pstatus, _ = _http_json("GET", f"{HAPI_BASE}/Patient/{pid}")
        cstatus, cbundle = _http_json("GET", f"{HAPI_BASE}/Condition?patient={pid}")
        conds = cbundle.get("total") if isinstance(cbundle, dict) else "?"
        print(f"Verify Patient/{pid}: GET={pstatus}, Conditions={conds}")

    # Only hard-fail if nothing was written (HAPI empty) — tolerate stray 4xx.
    return 0 if total else 1


if __name__ == "__main__":
    sys.exit(main())
