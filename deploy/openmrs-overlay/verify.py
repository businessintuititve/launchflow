#!/usr/bin/env python3
"""Verify the CareOS OpenMRS overlay was applied correctly."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from apply import DEFAULT_ENV, load_env, docker_exec_text


def ok(msg: str) -> None:
    print(f"  \033[32mOK\033[0m {msg}")


def fail(msg: str) -> None:
    print(f"  \033[31mFAIL\033[0m {msg}")


def shell(container: str, cmd: str) -> str:
    result = subprocess.run(
        ["docker", "exec", container, "sh", "-lc", cmd],
        capture_output=True, text=True, check=False,
    )
    return result.stdout.strip() + (result.stderr.strip() if result.returncode != 0 else "")


def main() -> int:
    env = load_env(DEFAULT_ENV)
    web = env["BAHMNI_WEB_CONTAINER"]
    db = env["OPENMRS_DB_CONTAINER"]
    root_var = env.get("OPENMRS_DB_ROOT_VAR", "MYSQL_ROOT_PASSWORD")
    api = env["CAREOS_API_BASE"]
    org = env["CAREOS_ORG_ID"]

    print("Verifying CareOS OpenMRS overlay...")

    # 1. HTML injection markers
    home = docker_exec_text(web, f"{env['WEB_ROOT']}/home/index.html")
    clinical = docker_exec_text(web, f"{env['WEB_ROOT']}/clinical/index.html")

    checks = [
        ("home redirect snippet", "CAREOS-OVERLAY:home-redirect" in home),
        ("login prefill snippet", "CAREOS-OVERLAY:login-prefill" in home),
        ("clinical bot snippet", "CAREOS-OVERLAY:clinical-bot" in clinical),
        ("clinical launcher snippet", "CAREOS-OVERLAY:clinical-launcher" in clinical),
        ("relational chart asset present", f"test -f {env['CONFIG_VOL']}/openmrs/apps/clinical/careos/relational.html"),
    ]

    for label, cond in checks:
        if isinstance(cond, str):
            # Shell test
            result = subprocess.run(["docker", "exec", web, "sh", "-lc", cond], capture_output=True)
            if result.returncode == 0:
                ok(label)
            else:
                fail(label)
        elif cond:
            ok(label)
        else:
            fail(label)

    # 2. relational.html defaults
    rel = docker_exec_text(web, f"{env['CONFIG_VOL']}/openmrs/apps/clinical/careos/relational.html")
    if api in rel and org in rel:
        ok(f"relational.html defaults point to api={api} orgId={org}")
    else:
        fail(f"relational.html defaults missing api={api} or orgId={org}")

    # 3. launcher orgId
    if f"&orgId={org}" in clinical:
        ok(f"launcher uses orgId={org}")
    else:
        fail("launcher missing correct orgId")

    # 4. All Patients tab configured
    ext_text = docker_exec_text(web, f"{env['CONFIG_VOL']}/openmrs/apps/clinical/extension.json")
    ext = json.loads(ext_text)
    allp = ext.get("bahmniClinicalPatientsSearchAllPatients", {})
    if allp.get("label") == "All Patients" and allp.get("order") == 0:
        ok("All Patients tab is order 0")
    else:
        fail("All Patients tab not set to order 0 / label missing")

    if allp.get("extensionParams", {}).get("searchHandler") == "emrapi.sqlSearch.allPatientsList":
        ok("All Patients search handler = allPatientsList")
    else:
        fail("All Patients search handler missing/incorrect")

    # 5. CareOS dashboard tab
    dash_text = docker_exec_text(web, f"{env['CONFIG_VOL']}/openmrs/apps/clinical/dashboard.json")
    dash = json.loads(dash_text)
    if "careosRelational" in dash:
        ok("careosRelational tab exists in dashboard.json")
        url = dash["careosRelational"]["sections"]["careosRelationalControl"]["config"]["template"]
        if f"api={api}" in url and f"orgId={org}" in url:
            ok("dashboard tab iframe URL has correct api/orgId")
        else:
            fail("dashboard tab iframe URL missing api/orgId")
    else:
        fail("careosRelational tab missing from dashboard.json")

    # 6. SQL global property
    gp = shell(db, f"mysql -uroot -p\"${root_var}\" -N -B -e \"SELECT property_value FROM global_property WHERE property='emrapi.sqlSearch.allPatientsList' LIMIT 1;\" {env['OPENMRS_DB']} 2>/dev/null")
    if "emrapi.sqlSearch" in gp or "select" in gp.lower():
        ok("emrapi.sqlSearch.allPatientsList global_property set")
    else:
        fail("emrapi.sqlSearch.allPatientsList global_property missing/empty")

    print("\nVerification complete. Address any FAIL items, then restart Bahmni web if HTML changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
