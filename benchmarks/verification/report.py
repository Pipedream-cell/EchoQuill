"""Summarize the saved run files; no model is needed."""
import json
from pathlib import Path
from statistics import median

folder = Path(__file__).resolve().parent
arms = ["plain", "v1.0", "v5.0", "v5.1"]


def read(name):
    return json.loads((folder / name).read_text(encoding="utf8"))


print("Candidate selection")
print("| Arm | Correct / 18 | TP | FP | FN | F1 | Median s / case | Total tokens |")
print("|---|---:|---:|---:|---:|---:|---:|---:|")
for arm in arms:
    rows = read(arm + ".json")["rows"]
    pairs = [(bool(g), i in r["published"]) for r in rows for i,g in enumerate(r["gold"])]
    tp = sum(g and hit for g,hit in pairs)
    fp = sum(not g and hit for g,hit in pairs)
    fn = sum(g and not hit for g,hit in pairs)
    print(f"| {arm} | {sum(g==hit for g,hit in pairs)}/18 | {tp} | {fp} | {fn} | {2*tp/(2*tp+fp+fn):.3f} | {median(r['seconds'] for r in rows):.2f} | {sum(r['tokens'] for r in rows)} |")

print("\nShort-answer extraction")
print("| Arm | Exact before review / 6 | Exact published / 6 | Published / 6 | Median s / case |")
print("|---|---:|---:|---:|---:|")
for arm in arms:
    rows = read(arm + "-slots.json")["rows"]
    print(f"| {arm} | {sum(r['gold'][0] for r in rows)}/6 | {sum(r['gold'][0] for r in rows if r['published'])}/6 | {sum(bool(r['published']) for r in rows)}/6 | {median(r['seconds'] for r in rows):.2f} |")

rows = read("stress.json")
print(f"\nForced approvals: withheld {sum(not r['passed'] and not r['expected'] for r in rows)}/{sum(not r['expected'] for r in rows)} unsupported claims. Retained {sum(r['passed'] and r['expected'] for r in rows)}/{sum(r['expected'] for r in rows)} supported claims.")
