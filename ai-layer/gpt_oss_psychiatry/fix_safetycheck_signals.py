#!/usr/bin/env python3
from pathlib import Path
import sys

ROOT = Path.home() / "Desktop" / "gpt_oss_psychiatry"
ENGINE = ROOT / "src/gpt_oss_psychiatry/reasoning/engine.py"

if not ENGINE.exists():
    sys.exit(f"Missing: {ENGINE}")

text = ENGINE.read_text(encoding="utf-8")
backup = Path(str(ENGINE) + ".bak_safetycheck_signals")
backup.write_text(text, encoding="utf-8")

old = "        return SafetyCheck(triggered=triggered, highest_priority=highest)\n"
new = "        return SafetyCheck(signals=triggered, highest_priority=highest)\n"

if old not in text:
    if new in text:
        print("SafetyCheck already uses signals=. No change needed.")
        sys.exit(0)
    sys.exit("Could not find the expected SafetyCheck constructor line.")

text = text.replace(old, new, 1)
ENGINE.write_text(text, encoding="utf-8")

print(f"Patched: {ENGINE}")
print(f"Backup:  {backup}")
print()
print("Now run:")
print(f"  cd {ROOT}")
print("  source .venv/bin/activate")
print("  pytest -q")
print("  ruff check src tests --fix")
print("  mypy src")
