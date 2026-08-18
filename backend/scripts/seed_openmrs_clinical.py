#!/usr/bin/env python3
"""Populate the native Bahmni/OpenMRS dashboard for the demo patients.

The CareOS relational view reads from HAPI, but the *native* Bahmni clinical
dashboard reads from OpenMRS. The demo patients had no OpenMRS clinical data, so
their dashboards were blank. This script writes, for each patient, data that the
Bahmni "General" dashboard renders:

  - Allergies      -> OpenMRS allergy REST  (POST /patient/{uuid}/allergy)
  - Diagnoses      -> Bahmni encounter transaction (coded diagnoses)
  - Observations   -> Bahmni encounter transaction (vitals + labs)
  - Drug orders    -> Bahmni encounter transaction (prescriptions), sent as a
                      separate transaction so a drug-order hiccup can't wipe the
                      diagnoses/observations.

Concepts/drugs are resolved by NAME at runtime against this instance's CIEL
dictionary (unresolved items are skipped, never fatal). Idempotent: a patient
that already has allergies / diagnoses is left alone.

Usage:
    python3 backend/scripts/seed_openmrs_clinical.py [--only <patientUuid>]

Env overrides: OPENMRS_REST (default https://localhost:8443/openmrs/ws/rest/v1),
OPENMRS_USER/OPENMRS_PASS (default superman/Admin123),
CAREOS_API (default http://localhost:8001) used to list the OpenMRS patients.
"""
from __future__ import annotations

import json
import os
import ssl
import sys
import urllib.parse
import urllib.request
from base64 import b64encode
from urllib.error import HTTPError, URLError

REST = os.getenv("OPENMRS_REST", "https://localhost:8443/openmrs/ws/rest/v1").rstrip("/")
EMRAPI = REST.replace("/ws/rest/v1", "/ws/rest/emrapi")
USER = os.getenv("OPENMRS_USER", "superman")
PASS = os.getenv("OPENMRS_PASS", "Admin123")
CAREOS_API = os.getenv("CAREOS_API", "http://localhost:8001").rstrip("/")

_AUTH = "Basic " + b64encode(f"{USER}:{PASS}".encode()).decode()
_CTX = ssl.create_default_context()
_CTX.check_hostname = False
_CTX.verify_mode = ssl.CERT_NONE

# ── Confirmed building-block UUIDs (from this instance) ──────────────────────
PROVIDER = "05d6752c-5e08-11ef-8f7c-0242ac120002"      # doctor - Neha Anand
LOCATION = "b5da9afd-b29a-4cbf-91c9-ccf2aa5f799e"      # Emergency (login location)
VISIT_OPD = "54f43754-c6ce-4472-890e-0f28acaeaea6"     # OPD visit type
ENC_CONSULT = "d34fe3ab-5e07-11ef-8f7c-0242ac120002"   # Consultation encounter type

SEVERITY = {
    "mild": "1498AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
    "moderate": "1499AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
    "severe": "1500AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
}
DRUG_ALLERGEN = {
    "Penicillins": "162297AAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
    "Sulfonamides": "162170AAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
    "NSAIDs": "162306AAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
    "Aspirin": "71617AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
    "Codeine": "73667AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
    "Statins": "162307AAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
    "ACE inhibitors": "162298AAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
}
REACTION = {
    "Anaphylaxis": "148888AAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
    "Bronchospasm": "108AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
    "Hives": "111061AAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
    "Rash": "512AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
    "GI upset": "139581AAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
    "Itching": "136455AAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
}

FALLBACK_PATIENTS = [
    {"id": "daaa4ac4-c5b6-4ec8-a857-0fa0a2ccd720", "name": "Emily Nguyen"},
    {"id": "6a612f3c-4fa1-4993-a063-3fb97fe0d561", "name": "David Kim"},
    {"id": "7048936d-4995-40a0-a82b-a8b85b91bdd7", "name": "Robert Reyes"},
    {"id": "1e930673-e9ad-42fa-bb21-b460fe8bbb26", "name": "Maria Santos"},
    {"id": "1e1d5b8b-25cb-4b3a-b0a0-9734314c3d6e", "name": "James Cooper"},
    {"id": "cce7e53d-c097-4827-a266-2657212a9b2b", "name": "James Rodriguez"},
    {"id": "1e9b028e-e1de-45eb-9f8a-fdb94ca97467", "name": "Sarah Chen"},
    {"id": "ae016c5a-56cf-4387-b6ff-b401c8d9db0c", "name": "Michael Johnson"},
    {"id": "cb9b22d7-4aff-4e01-ba9c-d42a6719e25d", "name": "Lisa Anderson"},
]

# Clinical themes. diagnoses/vitals/labs/drugs are resolved by NAME at runtime;
# allergies reference the hardcoded drug-allergen + reaction UUIDs above.
PROFILES = [
    {
        "diagnoses": ["Diabetes", "Hypertension", "Hyperlipidemia", "Chronic kidney disease"],
        "allergies": [("Penicillins", "Anaphylaxis", "severe")],
        "vitals": [("Pulse", 82), ("Weight (kg)", 88), ("Height (cm)", 172), ("Temperature (C)", 36.8)],
        "labs": [("Haemoglobin", 12.1), ("Serum creatinine", 1.6), ("Total Cholesterol", 244), ("Blood urea nitrogen", 28)],
        "drugs": [("Metformin", 1, "Twice a day", 30), ("Amlodipine", 1, "Once a day", 30), ("Atorvastatin", 1, "Once a day", 30)],
    },
    {
        "diagnoses": ["Asthma", "Chronic obstructive pulmonary disease", "Gastroesophageal reflux disease", "Anxiety"],
        "allergies": [("Aspirin", "Bronchospasm", "severe")],
        "vitals": [("Pulse", 92), ("Respiratory rate", 22), ("Weight (kg)", 70), ("Height (cm)", 168)],
        "labs": [("Haemoglobin", 13.4), ("White blood cells", 9.1)],
        "drugs": [("Salbutamol", 2, "Four times a day", 30), ("Prednisolone", 1, "Once a day", 5), ("Omeprazole", 1, "Once a day", 30)],
    },
    {
        "diagnoses": ["Coronary artery disease", "Hyperlipidemia", "Hypothyroidism", "Diabetes"],
        "allergies": [("Sulfonamides", "Hives", "severe"), ("Codeine", "GI upset", "moderate")],
        "vitals": [("Pulse", 76), ("Weight (kg)", 84), ("Height (cm)", 175), ("Temperature (C)", 36.6)],
        "labs": [("Total Cholesterol", 262), ("Haemoglobin", 13.0), ("Glycosylated hemoglobin", 7.4)],
        "drugs": [("Aspirin", 1, "Once a day", 90), ("Atenolol", 1, "Once a day", 30), ("Levothyroxine", 1, "Once a day", 30)],
    },
    {
        "diagnoses": ["Depression", "Migraine", "Hypertension", "Obesity"],
        "allergies": [("Codeine", "Rash", "severe")],
        "vitals": [("Pulse", 84), ("Weight (kg)", 98), ("Height (cm)", 170), ("Temperature (C)", 36.9)],
        "labs": [("Haemoglobin", 12.8), ("Thyroid stimulating hormone", 2.1)],
        "drugs": [("Amitriptyline", 1, "Once a day", 30), ("Losartan", 1, "Once a day", 30), ("Paracetamol", 2, "Thrice a day", 5)],
    },
    {
        "diagnoses": ["Rheumatoid arthritis", "Osteoporosis", "Hypertension", "Anaemia"],
        "allergies": [("NSAIDs", "Anaphylaxis", "severe"), ("Penicillins", "Hives", "moderate")],
        "vitals": [("Pulse", 88), ("Weight (kg)", 64), ("Height (cm)", 160), ("Temperature (C)", 37.0)],
        "labs": [("Haemoglobin", 10.2), ("Erythrocyte sedimentation rate", 42), ("C-reactive protein", 18)],
        "drugs": [("Prednisolone", 1, "Once a day", 30), ("Ibuprofen", 1, "Thrice a day", 15), ("Ferrous sulfate", 1, "Twice a day", 30)],
    },
]


def _req(method: str, url: str, body: dict | None = None):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Authorization": _AUTH, "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=40, context=_CTX) as resp:
            raw = resp.read().decode() or "{}"
            return resp.status, json.loads(raw)
    except HTTPError as exc:
        return exc.code, {"error": exc.read().decode()[:500]}
    except URLError as exc:
        return 0, {"error": str(exc)}


# ── concept / drug resolvers (cached) ────────────────────────────────────────
_concept_cache: dict[str, str | None] = {}
_drug_cache: dict[str, tuple[str, str] | None] = {}


def resolve_concept(name: str, want_class: str | None = None) -> str | None:
    key = f"{name}|{want_class}"
    if key in _concept_cache:
        return _concept_cache[key]
    status, d = _req("GET", f"{REST}/concept?q={urllib.parse.quote(name)}&limit=8"
                            f"&v=custom:(uuid,display,conceptClass:(display),datatype:(display))")
    uuid = None
    results = d.get("results", []) if isinstance(d, dict) else []
    for r in results:
        cls = (r.get("conceptClass") or {}).get("display")
        if want_class and cls != want_class:
            continue
        uuid = r["uuid"]
        break
    if uuid is None and results and not want_class:
        uuid = results[0]["uuid"]
    _concept_cache[key] = uuid
    return uuid


def resolve_drug(name: str) -> tuple[str, str] | None:
    if name in _drug_cache:
        return _drug_cache[name]
    status, d = _req("GET", f"{REST}/drug?q={urllib.parse.quote(name)}&limit=5&v=custom:(uuid,display,concept:(uuid))")
    results = d.get("results", []) if isinstance(d, dict) else []
    if results:
        pair = (results[0]["uuid"], results[0].get("concept", {}).get("uuid"))
    else:
        pair = None
    _drug_cache[name] = pair
    return pair


# ── per-patient writes ───────────────────────────────────────────────────────

def get_or_create_visit(uuid: str) -> str | None:
    status, d = _req("GET", f"{REST}/visit?patient={uuid}&includeInactive=false&v=custom:(uuid)&limit=1")
    res = d.get("results", []) if isinstance(d, dict) else []
    if res:
        return res[0]["uuid"]
    status, d = _req("POST", f"{REST}/visit", {
        "patient": uuid, "visitType": VISIT_OPD, "location": LOCATION,
    })
    if status in (200, 201):
        return d.get("uuid")
    print(f"    ! visit create failed ({status}): {str(d.get('error'))[:160]}")
    return None


def add_allergies(uuid: str, profile: dict) -> int:
    status, existing = _req("GET", f"{REST}/patient/{uuid}/allergy?v=custom:(uuid)")
    if isinstance(existing, dict) and existing.get("results"):
        print("    allergies: already present, skipping")
        return 0
    added = 0
    for allergen_name, reaction_name, severity in profile["allergies"]:
        allergen = DRUG_ALLERGEN.get(allergen_name)
        reaction = REACTION.get(reaction_name)
        if not allergen:
            continue
        body = {
            "allergen": {"allergenType": "DRUG", "codedAllergen": {"uuid": allergen}},
            "severity": {"uuid": SEVERITY.get(severity, SEVERITY["moderate"])},
            "comment": "CareOS demo",
        }
        if reaction:
            body["reactions"] = [{"reaction": {"uuid": reaction}}]
        st, d = _req("POST", f"{REST}/patient/{uuid}/allergy", body)
        if st in (200, 201):
            added += 1
        else:
            print(f"    ! allergy {allergen_name} failed ({st}): {str(d.get('error'))[:160]}")
    print(f"    allergies: +{added}")
    return added


def has_diagnoses(uuid: str) -> bool:
    status, d = _req("GET", f"{REST}/bahmnicore/diagnosis/search/patientDiagnoses?patientUuid={uuid}&v=custom:(uuid)")
    return status == 200 and isinstance(d, list) and len(d) > 0


def has_drug_orders(uuid: str) -> bool:
    status, d = _req("GET", f"{REST}/order?patient={uuid}&t=drugorder&v=custom:(uuid)&limit=1")
    return status == 200 and isinstance(d, dict) and bool(d.get("results"))


def build_observations(profile: dict) -> list[dict]:
    obs = []
    for name, value in profile["vitals"] + profile["labs"]:
        cuuid = resolve_concept(name)
        if cuuid:
            obs.append({"concept": {"uuid": cuuid}, "value": value})
    return obs


def build_diagnoses(profile: dict) -> list[dict]:
    out = []
    for i, name in enumerate(profile["diagnoses"]):
        cuuid = resolve_concept(name, want_class="Diagnosis")
        if cuuid:
            out.append({
                "codedAnswer": {"uuid": cuuid},
                "order": "PRIMARY" if i == 0 else "SECONDARY",
                "certainty": "CONFIRMED",
                "diagnosisDateTime": None,
            })
    return out


def post_encounter(uuid: str, visit: str, observations=None, diagnoses=None, drug_orders=None):
    body = {
        "patientUuid": uuid,
        "visitUuid": visit,
        "visitTypeUuid": VISIT_OPD,
        "encounterTypeUuid": ENC_CONSULT,
        "locationUuid": LOCATION,
        "providers": [{"uuid": PROVIDER}],
    }
    if observations:
        body["observations"] = observations
    if diagnoses:
        body["diagnoses"] = diagnoses
    if drug_orders:
        body["drugOrders"] = drug_orders
    return _req("POST", f"{REST}/bahmnicore/bahmniencounter", body)


def _frequency_per_day(freq: str) -> int:
    mapping = {
        "Once a day": 1, "Twice a day": 2, "Thrice a day": 3,
        "Four times a day": 4, "Every Hour": 24, "Every 2 hours": 12,
        "Every 3 hours": 8, "Every 4 hours": 6,
    }
    return mapping.get(freq, 1)


def build_drug_orders(profile: dict) -> list[dict]:
    orders = []
    for name, dose, freq, days in profile["drugs"]:
        resolved = resolve_drug(name)
        if not resolved:
            continue
        duuid, cuuid = resolved
        per_day = _frequency_per_day(freq)
        quantity = dose * per_day * days
        orders.append({
            "drug": {"uuid": duuid},
            "concept": {"uuid": cuuid},
            "dosingInstructionType": "Free Text",
            "dosingInstructions": {
                "dose": dose, "doseUnits": "Tablet", "route": "Oral",
                "frequency": freq, "administrationInstructions": f"Take {dose} tablet(s) {freq.lower()} for {days} days",
                "asNeeded": False,
            },
            "durationUnits": "Days", "duration": days,
            "quantity": quantity, "quantityUnits": "Tablet",
            "careSetting": "OUTPATIENT",
        })
    return orders


def load_patients() -> list[dict]:
    status, orgs = _req("GET", f"{CAREOS_API}/api/organizations")
    if status == 200 and isinstance(orgs, list):
        om = next((o for o in orgs if o.get("ehr_vendor") == "openmrs"), None)
        if om:
            st, pick = _req("GET", f"{CAREOS_API}/api/relational/org/{om['id']}/patients?count=100")
            if st == 200 and isinstance(pick, dict) and pick.get("patients"):
                return pick["patients"]
    print("Using fallback patient roster.")
    return FALLBACK_PATIENTS


def main() -> int:
    only = None
    if "--only" in sys.argv:
        only = sys.argv[sys.argv.index("--only") + 1]

    patients = load_patients()
    if only:
        patients = [p for p in patients if p["id"] == only] or [{"id": only, "name": only}]

    for idx, p in enumerate(patients):
        uuid, name = p["id"], p.get("name", p["id"])
        profile = PROFILES[idx % len(PROFILES)]
        print(f"\n[{idx+1}/{len(patients)}] {name}  {uuid}")

        visit = get_or_create_visit(uuid)
        if not visit:
            continue

        add_allergies(uuid, profile)

        if has_diagnoses(uuid):
            print("    diagnoses/obs: already present, skipping encounter")
        else:
            obs = build_observations(profile)
            dx = build_diagnoses(profile)
            st, d = post_encounter(uuid, visit, observations=obs, diagnoses=dx)
            if st in (200, 201):
                print(f"    encounter (dx={len(dx)}, obs={len(obs)}): OK")
            else:
                print(f"    ! encounter failed ({st}): {str(d.get('error'))[:240]}")

        orders = build_drug_orders(profile)
        if has_drug_orders(uuid):
            print("    drug orders: already present, skipping")
            orders = []
        if orders:
            st, d = post_encounter(uuid, visit, drug_orders=orders)
            if st in (200, 201):
                print(f"    drug orders (+{len(orders)}): OK")
            else:
                print(f"    ! drug orders failed ({st}): {str(d.get('error'))[:240]}")
        else:
            print("    drug orders: no drugs resolved")

    return 0


if __name__ == "__main__":
    sys.exit(main())
