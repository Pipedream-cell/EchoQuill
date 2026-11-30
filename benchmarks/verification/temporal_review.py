"""Replay the fixed holdout through the renderer and SQLite, forcing host approval."""
import json
import os
import sqlite3
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / ".agents/skills/echoquill/scripts"))
from memory import ingest, query
from render import render
from verify import form

if not os.getenv("ECHOQUILL_NLI_MODEL"):
    raise SystemExit("Configure the independent verifier")
rows = []
for first, middle, last, claim, gold in json.loads((here/"temporal-holdout.json").read_text(encoding="utf-8-sig")):
    ledger = {"version":1,"source":"holdout.txt","segments":[
        {"id":f"S{i}", "raw":s, "start":None, "end":None}
        for i,s in enumerate([first,middle,last]) if s]}
    item = {"kind":"decision","text":claim,"evidence":[{"id":"S0","quote":first}]}
    draft = {"title":"Review","mode":"meeting","items":[item],"corrections":[]}
    item["review"] = form(ledger,draft,item)
    for fact in item["review"]["facts"]:
        fact.update(status="Supported",reason="Forced host approval",sources=["S0"])
    _,body,audit = render(ledger,draft)
    with sqlite3.connect(":memory:") as db:
        ingest(db,"M","2026-11-30",ledger,draft)
        current = bool(query(db,"decisions"))
        disputed = bool(query(db,"disputes"))
    rows.append(dict(claim=claim,gold=gold,current=current,disputed=disputed,body=body,audit=audit))
(here/"temporal-observations.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf8")
tp=sum(r["current"] and r["gold"] for r in rows)
fp=sum(r["current"] and not r["gold"] for r in rows)
fn=sum(not r["current"] and r["gold"] for r in rows)
print("Trusted precision, recall, F1:",tp/(tp+fp),tp/(tp+fn),2*tp/(2*tp+fp+fn))
print("Risk recall, false alarm, unflagged error / all false, contamination / current:",
      sum(r["disputed"] and not r["gold"] for r in rows)/4,
      sum(r["disputed"] and r["gold"] for r in rows)/4,fp/4,fp/(tp+fp))
