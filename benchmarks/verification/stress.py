"""Replay intentionally overconfident reviews through the same publication gate."""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".agents/skills/echoquill/scripts"))
from verify import form, verify
import os

if not os.environ.get("ECHOQUILL_NLI_MODEL"):
    raise SystemExit("Set ECHOQUILL_NLI_MODEL")
here = Path(__file__).resolve().parent
rows = []
for n, (source, claims, labels) in enumerate(json.loads((here / "cases.json").read_text(encoding="utf8"))):
    ledger = {"segments": [{"id": "S0001", "raw": source}]}
    for claim, expected in zip(claims, labels):
        item = {"kind": "context", "text": claim, "evidence": [{"id": "S0001", "quote": source}]}
        draft = {"mode": "meeting", "items": [item]}
        item["review"] = form(ledger, draft, item)
        for fact in item["review"]["facts"]:
            fact.update(status="Supported", reason="Injected positive host verdict", sources=["S0001"])
        start = time.perf_counter()
        result, audit = verify(ledger, draft, item)
        rows.append(dict(case=n, claim=claim, expected=expected, passed=result is not None,
                         seconds=time.perf_counter()-start, audit=audit))
Path(sys.argv[1]).write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf8")
