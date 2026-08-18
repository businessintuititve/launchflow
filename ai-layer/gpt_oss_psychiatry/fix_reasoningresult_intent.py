#!/usr/bin/env python3
from pathlib import Path
import sys

PROJECT = Path.home() / "Desktop" / "gpt_oss_psychiatry"
ENGINE = PROJECT / "src" / "gpt_oss_psychiatry" / "reasoning" / "engine.py"

if not ENGINE.exists():
    sys.exit(f"engine.py not found at {ENGINE}")

text = ENGINE.read_text(encoding="utf-8")
backup = ENGINE.with_suffix(".py.bak_reasoningresult_intent")

old = "    intent: IntentInference\n"
new = "    intent: IntentInference = Field(default_factory=IntentInference)\n"

if old not in text:
    if new in text:
        print("ReasoningResult.intent already has a default. No change needed.")
        sys.exit(0)
    sys.exit("Could not find exact line: '    intent: IntentInference'")

backup.write_text(text, encoding="utf-8")
text = text.replace(old, new, 1)
ENGINE.write_text(text, encoding="utf-8")

print(f"Patched: {ENGINE}")
print(f"Backup:  {backup}")
print()
print("Run:")
print(f"  cd {PROJECT}")
print("  source .venv/bin/activate")
print("  pytest -q")
print("  ruff check src tests --fix")
print("  mypy src")
