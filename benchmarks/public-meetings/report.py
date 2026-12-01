"""Print the published and unflagged candidate-selection scores."""
import json
from pathlib import Path
from statistics import median

root = Path(__file__).resolve().parent
manifest = json.loads((root / "manifest.json").read_text(encoding="utf8"))
print("| Arm | Correct | Published F1 | False published | Flagged (true / false) | Unflagged precision / recall | Median seconds |")
print("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
for arm in ("plain", "v1.0", "v5.0", "v5.2"):
    rows = json.loads((root / f"{arm}.json").read_text(encoding="utf8"))["rows"]
    assert sorted(row["case"] for row in rows) == list(range(len(manifest)))
    tp = tn = fp = fn = flagged_true = flagged_false = 0
    for row in rows:
        gold = manifest[row["case"]]["gold"]
        assert row["gold"] == gold
        published = set(row["published"])
        flagged = {i for audit in row["audits"] for i in audit["disputed"]}
        assert flagged <= published <= set(range(len(gold)))
        for i, label in enumerate(gold):
            tp += label == 1 and i in published
            tn += label == 0 and i not in published
            fp += label == 0 and i in published
            fn += label == 1 and i not in published
            flagged_true += label == 1 and i in flagged
            flagged_false += label == 0 and i in flagged
    def ratio(n, d):
        return f"{n/d:.1%}" if d else "n/a"
    unflagged_tp = tp - flagged_true
    precision = ratio(unflagged_tp, tp + fp - flagged_true - flagged_false)
    recall = ratio(unflagged_tp, tp + fn)
    seconds = median(row["seconds"] for row in rows)
    print(f"| {arm} | {tp + tn}/{tp + tn + fp + fn} | {ratio(2*tp, 2*tp+fp+fn)} | {fp} | {flagged_true} / {flagged_false} | {precision} / {recall} | {seconds:.2f} |")
