"""
Builds a FHIR R4 collection Bundle from the internal canonical store for a
record-request download. Scope filters which resource types are included.

Only resource types we can construct from internal data are emitted; anything
else in the requested scope is ignored gracefully.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session


def _patient_resource(p) -> dict:
    name = {"family": p.last_name or "", "given": [p.first_name] if p.first_name else []}
    res = {
        "resourceType": "Patient",
        "id": str(p.id),
        "name": [name],
        "gender": (p.gender or "unknown").lower() if p.gender else "unknown",
    }
    if p.date_of_birth:
        res["birthDate"] = p.date_of_birth.isoformat()
    telecom = []
    if p.email:
        telecom.append({"system": "email", "value": p.email})
    if p.phone:
        telecom.append({"system": "phone", "value": p.phone})
    if telecom:
        res["telecom"] = telecom
    return res


def _condition(d, patient_id: int) -> dict:
    res = {
        "resourceType": "Condition",
        "id": f"c{d.id}",
        "subject": {"reference": f"Patient/{patient_id}"},
        "clinicalStatus": {"coding": [{
            "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
            "code": (d.status or "active"),
        }]},
        "code": {"text": d.description or (d.code or "Condition")},
    }
    if getattr(d, "date_diagnosed", None):
        res["onsetDateTime"] = d.date_diagnosed.isoformat()
    return res


def _allergy(a, patient_id: int) -> dict:
    return {
        "resourceType": "AllergyIntolerance",
        "id": f"a{a.id}",
        "patient": {"reference": f"Patient/{patient_id}"},
        "code": {"text": a.allergen or "Allergen"},
        "reaction": [{
            "manifestation": [{"text": a.reaction or "unknown"}],
            "severity": (a.severity.value if getattr(a, "severity", None) else "moderate"),
        }],
    }


def _medication_request(m, patient_id: int) -> dict:
    res = {
        "resourceType": "MedicationRequest",
        "id": f"m{m.id}",
        "status": "active",
        "intent": "order",
        "subject": {"reference": f"Patient/{patient_id}"},
        "medicationCodeableConcept": {"text": m.name or "Medication"},
    }
    dosage = " ".join(x for x in [m.dosage or "", m.frequency or ""] if x).strip()
    if dosage:
        res["dosageInstruction"] = [{"text": dosage}]
    return res


def _observation(l, patient_id: int) -> dict:
    res = {
        "resourceType": "Observation",
        "id": f"l{l.id}",
        "status": "final",
        "category": [{"coding": [{
            "system": "http://terminology.hl7.org/CodeSystem/observation-category",
            "code": "laboratory",
        }]}],
        "code": {"text": l.test_name or "Lab"},
        "subject": {"reference": f"Patient/{patient_id}"},
    }
    if l.value is not None:
        try:
            res["valueQuantity"] = {"value": float(l.value), "unit": l.unit or ""}
        except (TypeError, ValueError):
            res["valueString"] = str(l.value)
    if getattr(l, "date", None):
        res["effectiveDateTime"] = l.date.isoformat()
    return res


def _encounter(e, patient_id: int) -> dict:
    res = {
        "resourceType": "Encounter",
        "id": f"e{e.id}",
        "status": "finished",
        "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "AMB"},
        "subject": {"reference": f"Patient/{patient_id}"},
    }
    if getattr(e, "type", None):
        res["type"] = [{"text": e.type}]
    if getattr(e, "date", None):
        res["period"] = {"start": e.date.isoformat()}
    return res


def build_patient_bundle(db: Session, patient_id: int, scope: Optional[list[str]] = None) -> tuple[dict, int]:
    """Return (FHIR collection Bundle, resource_count) for the requested scope."""
    from app.models import Patient, Diagnosis, Medication, Allergy, LabResult, Encounter

    p = db.query(Patient).get(patient_id)
    if not p:
        return {"resourceType": "Bundle", "type": "collection", "total": 0, "entry": []}, 0

    want = set(scope) if scope else {
        "Patient", "Condition", "AllergyIntolerance", "MedicationRequest", "Observation", "Encounter",
    }
    entries: list[dict] = []

    if "Patient" in want:
        entries.append({"resource": _patient_resource(p)})
    if "Condition" in want:
        for d in db.query(Diagnosis).filter(Diagnosis.patient_id == patient_id).all():
            entries.append({"resource": _condition(d, patient_id)})
    if "AllergyIntolerance" in want:
        for a in db.query(Allergy).filter(Allergy.patient_id == patient_id).all():
            entries.append({"resource": _allergy(a, patient_id)})
    if "MedicationRequest" in want:
        for m in db.query(Medication).filter(Medication.patient_id == patient_id).all():
            entries.append({"resource": _medication_request(m, patient_id)})
    if "Observation" in want:
        for l in db.query(LabResult).filter(LabResult.patient_id == patient_id).all():
            entries.append({"resource": _observation(l, patient_id)})
    if "Encounter" in want:
        for e in db.query(Encounter).filter(Encounter.patient_id == patient_id).all():
            entries.append({"resource": _encounter(e, patient_id)})

    bundle = {
        "resourceType": "Bundle",
        "type": "collection",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "total": len(entries),
        "entry": entries,
    }
    return bundle, len(entries)
