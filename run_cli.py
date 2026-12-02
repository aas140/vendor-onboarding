import sys, json
from app.engine import evaluate
from app.models import VendorSubmission

sys.stdout.reconfigure(encoding="utf-8")   # lets emojis print on Windows

with open(sys.argv[1], encoding="utf-8") as f:
    d = evaluate(VendorSubmission(**json.load(f)))

print(f"\nSTATUS: {d.status.value.upper()}\n{d.summary}\n")
for r in d.results:
    icon = {"pass": "✅", "pending": "🟡", "fail": "❌", "skip": "⚪"}[r.outcome.value]
    print(f"{icon} {r.rule_id}: {r.message}")
if d.actions_needed:
    print("\nNEEDED FROM VENDOR:")
    for a in d.actions_needed:
        print(" -", a)