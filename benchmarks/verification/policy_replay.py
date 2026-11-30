"""Replay saved v5.0 publication decisions, or inject positive reviews for every claim."""
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / ".agents/skills/echoquill/scripts"))
from nli import gate, model

directory = os.environ["ECHOQUILL_NLI_MODEL"]
classifier = model(directory)
cases = json.loads((HERE / "cases.json").read_text(encoding="utf8"))
accepted = {r["case"]:r["published"] for r in json.loads((HERE / "v5.0.json").read_text(encoding="utf8"))["rows"]}
results = []
for n, (source, claims, labels) in enumerate(cases):
    ledger = {"segments": [{"id":"S1", "raw":source}]}
    for i, (claim, label) in enumerate(zip(claims, labels)):
        item = {"kind":"context","text":claim,"evidence":[{"id":"S1","quote":source}]}
        old, reason = classifier.predict(source, claim)
        passed, audit = gate(directory, ledger, item, [])
        focus = next((x[2] for x in audit if x[0]=="nli.focus"), None)
        if focus is None:
            from nli import sentences, terms
            w = terms(claim)
            sentence = max(sentences(source),key=lambda s:len(w & terms(s))/max(1,len(w | terms(s))))
            focus = classifier.predict(sentence, claim)[0]
        weaker = re.search(r"entailment \(([0-9.]+)\)", reason)
        strategies = [True, old=="Supported", bool(weaker and float(weaker[1])>=0.5),
                      focus=="Supported", True, passed is not None]
        results.append(dict(case=n,claim=claim,gold=label,host=i in accepted[n],strategies=strategies,audit=audit))
(HERE/"policy-replay.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf8")
print("| Policy | Frozen TP / FP / FN | Forced approvals TP / FP / FN |")
print("|---|---:|---:|")
for i,name in enumerate(["Host only","Whole segment, hard 0.80","Whole segment, hard 0.50","Focused sentence, hard 0.80","Advisory only","Structured checks + advisory"]):
    counts = []
    for forced in (False,True):
        pairs=[(r["gold"],(forced or r["host"]) and r["strategies"][i]) for r in results]
        counts.append(" / ".join(str(sum(1 for g,p in pairs if (g,p)==target)) for target in [(1,True),(0,True),(1,False)]))
    print("| "+ " | ".join([name,*counts])+" |")
