#!/usr/bin/env python3
from pathlib import Path
import re
import sys

ROOT = Path.home() / "Desktop" / "gpt_oss_psychiatry"
ENGINE = ROOT / "src/gpt_oss_psychiatry/reasoning/engine.py"
EVAL = ROOT / "src/gpt_oss_psychiatry/reasoning/disorder_evaluators.py"
VALIDATORS = ROOT / "src/gpt_oss_psychiatry/knowledge/seed/validators.py"

for p in (ENGINE, EVAL, VALIDATORS):
    if not p.exists():
        sys.exit(f"Missing expected file: {p}")

def make_backup(path, suffix):
    backup = Path(str(path) + suffix)
    backup.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    return backup

# 1) Safety keywords
engine = ENGINE.read_text(encoding="utf-8")
make_backup(ENGINE, ".bak_safety")

for pattern in (
    r'(SafetyFlag\.SUICIDALITY\s*:\s*\[)([^\]]*)(\])',
    r'(SafetyFlag\.SUICIDALITY\s*:\s*\()([^\)]*)(\))',
):
    m = re.search(pattern, engine, flags=re.S)
    if m:
        body = m.group(2)
        additions = [
            "kill myself",
            "want to kill myself",
            "better off dead",
            "end my life",
            "suicidal",
            "suicide",
        ]
        missing = [x for x in additions if x not in body]
        if missing:
            prefix = body.rstrip()
            if prefix and not prefix.rstrip().endswith(","):
                prefix += ","
            if prefix:
                prefix += " "
            prefix += ", ".join(repr(x) for x in missing)
            engine = engine[:m.start(2)] + prefix + engine[m.end(2):]
        break
else:
    print("WARNING: could not locate SafetyFlag.SUICIDALITY keyword list")

ENGINE.write_text(engine, encoding="utf-8")

# 2) Bipolar evaluator phrase coverage
evaluator = EVAL.read_text(encoding="utf-8")
make_backup(EVAL, ".bak_bipolar")

# Add natural-language variants to the existing mania_terms list.
repls = {
    '"decreased need for sleep", "no need for sleep",': '"decreased need for sleep", "no need for sleep", "barely slept", "barely sleep", "didn\'t sleep", "did not sleep",',
    '"reckless", "impulsive", "shopping spree", "irritable",': '"reckless", "impulsive", "shopping spree", "spending spree", "spent a lot of money", "spent $", "energetic", "incredibly energetic", "full of energy", "irritable",',
}
for old, new in repls.items():
    if old in evaluator:
        evaluator = evaluator.replace(old, new, 1)

EVAL.write_text(evaluator, encoding="utf-8")

# 3) Duration validator semantics
validators = VALIDATORS.read_text(encoding="utf-8")
make_backup(VALIDATORS, ".bak_duration")

old = '    if record.required_duration_days is None:\n        errors.append("required_duration_days is not set")\n'
new = '''    duration_not_applicable = (
        "Due to Another Medical Condition" in record.concept.name
        or "Substance/Medication-Induced" in record.concept.name
    )
    if record.required_duration_days is None and not duration_not_applicable:
        errors.append("required_duration_days is not set")
'''
if old in validators:
    validators = validators.replace(old, new, 1)
else:
    print("WARNING: duration validator block not found")

VALIDATORS.write_text(validators, encoding="utf-8")

print("Patched remaining issues.")
print("Run:")
print(f"  cd {ROOT}")
print("  source .venv/bin/activate")
print("  pytest -q")
print("  ruff check src tests --fix")
print("  mypy src")
