import json, os, shutil

base = "/cfg/openmrs/apps"
home_path = os.path.join(base, "home", "extension.json")
cl_path = os.path.join(base, "clinical", "extension.json")


def backup(p):
    b = p + ".careosbak2"
    if os.path.exists(p) and not os.path.exists(b):
        shutil.copy2(p, b)


# Parse both first so a bad file aborts before any write.
with open(home_path) as f:
    home = json.load(f)
with open(cl_path) as f:
    clin = json.load(f)

backup(home_path)
backup(cl_path)

# HOME: keep only the Clinical tile, relabeled "Clinician View".
tile = home.get("clinical") or {
    "id": "bahmni.clinical",
    "extensionPointId": "org.bahmni.home.dashboard",
    "type": "link",
    "icon": "fa-stethoscope",
    "requiredPrivilege": "app:clinical",
}
tile.pop("translationKey", None)
tile["label"] = "Clinician View"
tile["url"] = "../clinical/index.html#/default/patient/search"
tile["order"] = 1
with open(home_path, "w") as f:
    json.dump({"clinical": tile}, f, indent=2)

# CLINICAL: make the "All Patients" tab list everyone and be the default landing tab.
allp = clin.get("bahmniClinicalPatientsSearchAllPatients")
if allp is not None:
    ep = allp.setdefault("extensionParams", {})
    ep["searchHandler"] = "emrapi.sqlSearch.allPatientsList"
    ep["forwardUrl"] = "#/default/patient/{{patientUuid}}/dashboard"
    ep.pop("translationKey", None)
    allp["label"] = "All Patients"
    allp["order"] = 0
    with open(cl_path, "w") as f:
        json.dump(clin, f, indent=2)
    print("OK clinical: All Patients tab ->", json.dumps(allp))
else:
    print("WARNING: bahmniClinicalPatientsSearchAllPatients not found")

print("OK home:", open(home_path).read())
