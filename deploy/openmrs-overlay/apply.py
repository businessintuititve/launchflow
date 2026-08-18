#!/usr/bin/env python3
"""CareOS OpenMRS overlay — idempotent production apply script.

Run from the package root after editing overlay.env.local:

    python3 apply.py [--env overlay.env.local]

What it does:
  1. Renders `assets/careos/relational.html` from its `.tmpl` with real env values.
  2. Copies the `careos/` assets into the Bahmni config volume.
  3. Injects the login prefill, home redirect, onboarding bot and launcher into
     the Bahmni web container's `home/index.html` and `clinical/index.html`.
  4. Merges the "All Patients" search handler and the "CareOS Relational" tab
     into `clinical/extension.json` and `clinical/dashboard.json`.
  5. Applies `allpatients.sql` to the OpenMRS MySQL database.

The script is idempotent: re-running it on a patched container updates rather
than duplicates the injected snippets (they are bounded by marker comments).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
DEFAULT_ENV = ROOT / "overlay.env"

SNIPPET_MARKERS = {
    "home-redirect": "CAREOS-OVERLAY:home-redirect",
    "login-prefill": "CAREOS-OVERLAY:login-prefill",
    "clinical-bot": "CAREOS-OVERLAY:clinical-bot",
    "clinical-launcher": "CAREOS-OVERLAY:clinical-launcher",
}


def load_env(env_path: Path) -> dict[str, str]:
    """Parse a simple KEY=VALUE .env file (no nested quotes)."""
    env: dict[str, str] = {}
    for raw in env_path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def render_template(tmpl: Path, env: dict[str, str]) -> str:
    text = tmpl.read_text()
    for key, value in env.items():
        text = text.replace(f"__{key}__", value)
    # Remaining placeholders are an error.
    missing = set(re.findall(r"__[A-Z0-9_]+__", text))
    if missing:
        raise SystemExit(f"Unset placeholders in {tmpl}: {', '.join(sorted(missing))}")
    return text


def docker_exec_text(container: str, path: str) -> str:
    result = subprocess.run(
        ["docker", "exec", container, "cat", path],
        capture_output=True, text=True, check=True,
    )
    return result.stdout


def docker_cp_to_container(src: Path, container: str, dst: str) -> None:
    subprocess.run(["docker", "cp", str(src), f"{container}:{dst}"], check=True)


def docker_cp_from_container(container: str, src: str, dst: Path) -> None:
    subprocess.run(["docker", "cp", f"{container}:{src}", str(dst)], check=True)


def ensure_dir(container: str, path: str) -> None:
    subprocess.run(
        ["docker", "exec", container, "mkdir", "-p", path],
        check=True,
    )


def container_is_running(container: str) -> bool:
    result = subprocess.run(
        ["docker", "ps", "--filter", f"name=^{container}$", "--format", "{{.Names}}"],
        capture_output=True, text=True, check=True,
    )
    return result.stdout.strip() == container


def replace_or_insert(text: str, marker: str, block: str, before: str = "</body>") -> str:
    """Replace an existing marked block or insert before `before`."""
    start = text.find(f"<!-- {marker} -->")
    end = text.find(f"<!-- /{marker} -->")
    if start != -1 and end != -1:
        end += len(f"<!-- /{marker} -->")
        return text[:start] + block + text[end:]
    if before not in text:
        raise SystemExit(f"Cannot find insertion anchor {before!r}")
    return text.replace(before, block + "\n" + before, 1)


def apply_careos_files(env: dict[str, str]) -> None:
    print("[1/5] Rendering and copying CareOS assets...")
    rel_tmpl = ASSETS / "careos" / "relational.html.tmpl"
    rel_out = ROOT / ".tmp_relational.html"
    rel_out.write_text(render_template(rel_tmpl, env))

    container = env["BAHMNI_WEB_CONTAINER"]
    target = f"{env['CONFIG_VOL']}/openmrs/apps/clinical/careos"
    ensure_dir(container, target)

    docker_cp_to_container(rel_out, container, f"{target}/relational.html")
    docker_cp_to_container(ASSETS / "careos" / "wrapper.html.tmpl", container, f"{target}/wrapper.html.tmpl")
    docker_cp_to_container(ASSETS / "careos" / "variants" / "fhir-relational.html", container, f"{target}/fhir-relational.html")
    docker_cp_to_container(ASSETS / "careos" / "variants" / "epic-fhir-relational.html", container, f"{target}/epic-fhir-relational.html")
    docker_cp_to_container(ASSETS / "careos" / "instruction-bot.html", container, f"{target}/instruction-bot.html")
    rel_out.unlink()
    print(f"  -> copied CareOS assets to {target}/")


def apply_home_html(env: dict[str, str]) -> None:
    print("[2/5] Patching home/index.html...")
    container = env["BAHMNI_WEB_CONTAINER"]
    remote = f"{env['WEB_ROOT']}/home/index.html"
    tmp = ROOT / ".tmp_home_index.html"

    text = docker_exec_text(container, remote)

    redirect_block = (ASSETS / "snippets" / "home-redirect.html").read_text()
    text = replace_or_insert(text, SNIPPET_MARKERS["home-redirect"], redirect_block, before="</body>")

    if env.get("CAREOS_PREFILL_LOGIN", "true").lower() == "true":
        tmpl = ASSETS / "snippets" / "home-login-prefill.html.tmpl"
        prefill_block = render_template(tmpl, env)
        text = replace_or_insert(text, SNIPPET_MARKERS["login-prefill"], prefill_block, before="</body>")
    else:
        # Remove any existing prefill snippet if disabled.
        text = remove_marked(text, SNIPPET_MARKERS["login-prefill"])

    tmp.write_text(text)
    docker_cp_to_container(tmp, container, remote)
    tmp.unlink()
    print("  -> home/index.html patched")


def apply_clinical_html(env: dict[str, str]) -> None:
    print("[3/5] Patching clinical/index.html...")
    container = env["BAHMNI_WEB_CONTAINER"]
    remote = f"{env['WEB_ROOT']}/clinical/index.html"
    tmp = ROOT / ".tmp_clinical_index.html"

    text = docker_exec_text(container, remote)

    bot = (ASSETS / "snippets" / "clinical-bot.html").read_text()
    launcher_tmpl = ASSETS / "snippets" / "clinical-launcher.html.tmpl"
    launcher = render_template(launcher_tmpl, env)

    text = replace_or_insert(text, SNIPPET_MARKERS["clinical-bot"], bot, before="</body>")
    text = replace_or_insert(text, SNIPPET_MARKERS["clinical-launcher"], launcher, before="</body>")

    tmp.write_text(text)
    docker_cp_to_container(tmp, container, remote)
    tmp.unlink()
    print("  -> clinical/index.html patched")


def apply_json_configs(env: dict[str, str]) -> None:
    print("[4/5] Patching clinical/extension.json and dashboard.json...")
    container = env["BAHMNI_WEB_CONTAINER"]
    config_dir = f"{env['CONFIG_VOL']}/openmrs/apps"

    for filename in ["clinical/extension.json", "clinical/dashboard.json"]:
        remote = f"{config_dir}/{filename}"
        local = ROOT / f".tmp_{filename.replace('/', '_')}"
        docker_cp_from_container(container, remote, local)

    # --- extension.json: promote "All Patients" search handler ---
    ext_path = ROOT / ".tmp_clinical_extension.json"
    ext = json.loads(ext_path.read_text())
    allp = ext.get("bahmniClinicalPatientsSearchAllPatients")
    if allp is None:
        # If missing entirely (rare), create it.
        allp = {
            "id": "bahmni.clinical.patients.search.allPatients",
            "extensionPointId": "org.bahmni.patient.search",
            "type": "config",
            "extensionParams": {
                "searchHandler": "emrapi.sqlSearch.allPatientsList",
                "translationKey": "All Patients",
                "forwardUrl": "#/default/patient/{{patientUuid}}/dashboard",
            },
            "label": "All Patients",
            "order": 0,
            "requiredPrivilege": "app:clinical",
        }
        ext["bahmniClinicalPatientsSearchAllPatients"] = allp
    else:
        allp["extensionParams"]["searchHandler"] = "emrapi.sqlSearch.allPatientsList"
        allp["extensionParams"]["translationKey"] = "All Patients"
        allp["extensionParams"]["forwardUrl"] = "#/default/patient/{{patientUuid}}/dashboard"
        allp["label"] = "All Patients"
        allp["order"] = 0

    # Sort JSON keys to keep diff stable.
    ext_path.write_text(json.dumps(ext, indent=2, sort_keys=True))
    docker_cp_to_container(ext_path, container, f"{config_dir}/clinical/extension.json")

    # --- dashboard.json: add CareOS Relational tab ---
    dash_path = ROOT / ".tmp_clinical_dashboard.json"
    dash = json.loads(dash_path.read_text())
    careos = dash.get("careosRelational")
    if careos is None:
        careos = {
            "translationKey": "DASHBOARD_TAB_CAREOS_KEY",
            "displayByDefault": False,
            "maxNoOfVisits": 1,
            "sections": {},
        }
        dash["careosRelational"] = careos

    cfg = f"{env['CAREOS_CONFIG_URL']}/relational.html"
    api_quoted = quote(env["CAREOS_API_BASE"], safe="/:")
    org = quote(env["CAREOS_ORG_ID"])
    # {{patient.uuid}} is an Angular interpolation expression: keep it raw.
    url = f"{cfg}?api={api_quoted}&orgId={org}&patientUuid={{patient.uuid}}"

    careos["translationKey"] = "DASHBOARD_TAB_CAREOS_KEY"
    careos["displayByDefault"] = False
    careos["maxNoOfVisits"] = 1
    careos["sections"]["careosRelationalControl"] = {
        "type": "custom",
        "displayOrder": 1,
        "config": {
            "title": "DASHBOARD_CAREOS_RELATIONAL_KEY",
            "template": f'<div style="position:absolute;top:0;left:0;right:0;bottom:0;width:100%;height:100%;margin:0;padding:0;border:0;display:flex;align-items:center;justify-content:center;background:#0d0f0a;"><iframe id="careos-frame" style="width:100%;height:100%;border:0;background:#0d0f0a;margin:0;padding:0;" src="{url}"></iframe></div>',
        },
    }

    dash_path.write_text(json.dumps(dash, indent=2, sort_keys=True))
    docker_cp_to_container(dash_path, container, f"{config_dir}/clinical/dashboard.json")

    for p in [ext_path, dash_path]:
        p.unlink()
    print("  -> extension.json and dashboard.json patched")


def apply_sql(env: dict[str, str]) -> None:
    print("[5/5] Applying allpatients.sql to OpenMRS...")
    db_container = env["OPENMRS_DB_CONTAINER"]
    db = env["OPENMRS_DB"]
    root_var = env.get("OPENMRS_DB_ROOT_VAR", "MYSQL_ROOT_PASSWORD")

    sql = (ASSETS / "sql" / "allpatients.sql").read_text()
    sql_path = ROOT / ".tmp_allpatients.sql"
    sql_path.write_text(sql)

    result = subprocess.run(
        ["docker", "cp", str(sql_path), f"{db_container}:/tmp/allpatients.sql"],
        check=True,
    )
    sql_path.unlink()

    exec_sql = (
        f"mysql -uroot -p\"${root_var}\" -D {db} -e \"source /tmp/allpatients.sql\""
    )
    subprocess.run(
        ["docker", "exec", db_container, "sh", "-lc", exec_sql],
        check=True,
    )
    print("  -> global_property 'emrapi.sqlSearch.allPatientsList' set")


def remove_marked(text: str, marker: str) -> str:
    start = text.find(f"<!-- {marker} -->")
    end = text.find(f"<!-- /{marker} -->")
    if start == -1 or end == -1:
        return text
    end += len(f"<!-- /{marker} -->")
    return text[:start] + text[end:]


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply the CareOS OpenMRS overlay.")
    parser.add_argument("--env", type=Path, default=DEFAULT_ENV,
                        help=f"Environment file (default: {DEFAULT_ENV})")
    args = parser.parse_args()

    if not args.env.exists():
        print(f"Env file not found: {args.env}", file=sys.stderr)
        print("Copy overlay.env to overlay.env.local and fill in real values.", file=sys.stderr)
        return 1

    env = load_env(args.env)
    required = ["BAHMNI_WEB_CONTAINER", "OPENMRS_DB_CONTAINER", "WEB_ROOT",
                "CONFIG_VOL", "CAREOS_API_BASE", "CAREOS_ORG_ID",
                "CAREOS_CONFIG_URL"]
    missing = [k for k in required if not env.get(k)]
    if missing:
        print(f"Missing required env vars: {', '.join(missing)}", file=sys.stderr)
        return 1

    if not container_is_running(env["BAHMNI_WEB_CONTAINER"]):
        print(f"Container not running: {env['BAHMNI_WEB_CONTAINER']}", file=sys.stderr)
        return 1

    if not container_is_running(env["OPENMRS_DB_CONTAINER"]):
        print(f"Container not running: {env['OPENMRS_DB_CONTAINER']}", file=sys.stderr)
        return 1

    apply_careos_files(env)
    apply_home_html(env)
    apply_clinical_html(env)
    apply_json_configs(env)
    apply_sql(env)

    print("\nCareOS overlay applied. Run `python3 verify.py` to confirm.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
