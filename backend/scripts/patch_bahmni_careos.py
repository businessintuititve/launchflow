#!/usr/bin/env python3
"""Patch the deployed Bahmni clinical shell for the CareOS demo.

Two changes, applied idempotently to
``/usr/local/apache2/htdocs/bahmni/clinical/index.html`` inside the running
``bahmni-standard-bahmni-web-1`` container:

1. **Enforce the instruction wizard.** Remove the close "x" and the
   click-outside-to-dismiss handler so the only way past the welcome modal is
   the "Got it, let's go" button, which records a ``careos-bot-completed`` flag.
   The modal therefore always launches (and blocks patient selection) until the
   clinician explicitly acknowledges it.

2. **Point the CareOS Relational launcher at the HAPI FHIR org** (default org
   id 6, ``CareOS HAPI FHIR Test``) instead of the OpenMRS org, so the chart is
   pulled from the HAPI test server the patients were mirrored into.

Re-runnable: already-patched files are detected and left as-is. The file lives
in the container image layer (not the read-only bahmni_config volume), so it is
writable via ``docker cp`` and reverts only if the container is recreated.

Usage:
    python3 backend/scripts/patch_bahmni_careos.py [HAPI_ORG_ID]
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

CONTAINER = "bahmni-standard-bahmni-web-1"
REMOTE = "/usr/local/apache2/htdocs/bahmni/clinical/index.html"


def main() -> int:
    org = sys.argv[1] if len(sys.argv) > 1 else "6"

    tmp = Path(tempfile.gettempdir()) / "careos-clinical-index.html"
    subprocess.run(["docker", "cp", f"{CONTAINER}:{REMOTE}", str(tmp)], check=True)
    text = tmp.read_text()
    original = text

    def sub(old: str, new: str, required: bool = True) -> None:
        nonlocal text
        if old in text:
            text = text.replace(old, new)
        elif required and new and new in text:
            pass  # already applied on a previous run
        elif required and new == "" :
            pass  # removal target already gone
        elif required:
            raise SystemExit(f"PATCH FAIL: anchor not found: {old[:70]!r}")

    # 1. Enforce the wizard (CTA-only dismissal, persistent until acknowledged).
    sub('<span id="careos-bot-close">&times;</span>', "")
    sub("if (sessionStorage.getItem('careos-bot-shown')) return;",
        "if (sessionStorage.getItem('careos-bot-completed')) return;")
    sub("sessionStorage.setItem('careos-bot-shown', 'true');", "")
    sub("var closeBtn = document.getElementById('careos-bot-close');",
        "var closeBtn = null;")
    sub("if (closeBtn) closeBtn.onclick = hide;", "")
    sub("if (cta) cta.onclick = hide;",
        "if (cta) cta.onclick = function(){ sessionStorage.setItem('careos-bot-completed','true'); hide(); };")
    sub("modal.addEventListener('click', function(e){ if (e.target === modal) hide(); });", "")
    sub("all pulled live via FHIR</div>",
        "all pulled live from the CareOS HAPI FHIR server</div>", required=False)

    # 2. Point the launcher at the HAPI FHIR org.
    sub("+ '&orgId=5';", "+ '&orgId=" + org + "';")

    # Final invariants (hold whether freshly patched or already patched).
    problems = []
    if "careos-bot-completed" not in text:
        problems.append("wizard completion flag missing")
    if ("orgId=" + org) not in text:
        problems.append(f"launcher not pointed at orgId={org}")
    if '<span id="careos-bot-close"' in text:
        problems.append("close-x span still present")
    if problems:
        raise SystemExit("PATCH FAIL: " + "; ".join(problems))

    if text == original:
        print("Deployed page already patched — no changes needed.")
    else:
        tmp.write_text(text)
        subprocess.run(["docker", "cp", str(tmp), f"{CONTAINER}:{REMOTE}"], check=True)
        print(f"Deployed page patched: wizard enforced (CTA-only) + launcher orgId={org}")

    # Verify against the authoritative in-container copy.
    check = subprocess.run(
        ["docker", "exec", CONTAINER, "sh", "-lc",
         "grep -c careos-bot-completed " + REMOTE + "; "
         "grep -o \"orgId=[0-9]*\" " + REMOTE + " | sort -u; "
         "grep -c careos-bot-close " + REMOTE + " || true"],
        capture_output=True, text=True,
    )
    print("In-container verification:\n" + check.stdout.strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
