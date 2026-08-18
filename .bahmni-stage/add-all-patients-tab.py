#!/usr/bin/env python3
import json
import sys

config_file = "/cfg/openmrs/apps/clinical/extension.json"

try:
    with open(config_file) as f:
        ext = json.load(f)
    
    # Add All Patients search tab
    ext["bahmniClinicalPatientsSearchAllPatients"] = {
        "id": "bahmni.clinical.patients.search.allPatients",
        "extensionPointId": "org.bahmni.patient.search",
        "type": "config",
        "extensionParams": {
            "searchHandler": "emrapi.sqlSearch.allPatientsList",
            "translationKey": "All Patients",
            "forwardUrl": "#/default/patient/{{patientUuid}}/dashboard"
        },
        "label": "All Patients",
        "order": 0,
        "requiredPrivilege": "app:clinical"
    }
    
    with open(config_file, "w") as f:
        json.dump(ext, f, indent=2)
    
    print("✓ All Patients tab added")
except Exception as e:
    print(f"Error: {e}", file=sys.stderr)
    sys.exit(1)
