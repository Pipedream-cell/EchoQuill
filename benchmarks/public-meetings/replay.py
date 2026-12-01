"""Replay candidate notes with frozen host approval against a verifier checkout."""
import argparse
import json
import os
import sys
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("checkout", type=Path)
parser.add_argument("cases", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
if not os.getenv("ECHOQUILL_NLI_MODEL"):
    parser.error("Set ECHOQUILL_NLI_MODEL to the verifier directory")
sys.path.insert(0, str(args.checkout / ".agents/skills/echoquill/scripts"))
from verify import form, review_state, verify

rows = []
for case, (source, claims, labels) in enumerate(json.loads(args.cases.read_text(encoding="utf8"))):
    ledger = {"version": 1, "source": "minutes", "segments": [
        {"id": "S1", "raw": source, "start": None, "end": None}]}
    for i, (claim, gold) in enumerate(zip(claims, labels, strict=True)):
        item = {"kind": "context", "text": claim, "evidence": [{"id": "S1", "quote": source}]}
        draft = {"title": "Replay", "mode": "meeting", "corrections": [], "items": [item]}
        item["review"] = form(ledger, draft, item)
        for fact in item["review"]["facts"]:
            fact.update(status="Supported", sources=["S1"], reason="Forced approval to isolate verifier")
        accepted, findings = verify(ledger, draft, item)
        observations = [[k, s, why.partition(" | ")[0]] for k, _, s, why, _ in findings
                        if k.startswith("nli.")]
        rows.append(dict(case=case, candidate=i, gold=gold, state=review_state(accepted, findings),
                         observations=observations))
args.output.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf8")
