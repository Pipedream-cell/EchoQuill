"""Run one isolated arm from the repository root. See README.md for the protocol."""
import argparse
import json
import os
import random
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("arm", choices=["plain", "v1.0", "v5.0", "v5.1", "v5.2"])
parser.add_argument("checkout", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("--task", choices=["selection","slots"], default="selection")
parser.add_argument("--cases", type=Path, help="Alternative selection fixtures")
parser.add_argument("--model", default="qwen3-vl:4b")
parser.add_argument("--seed", type=int, default=51)
args = parser.parse_args()
if args.cases and args.task != "selection":
    parser.error("--cases requires the selection task")
if args.arm in ("v1.0", "v5.0", "v5.2"):
    def revision(ref):
        return subprocess.check_output(["git", "-C", str(args.checkout), "rev-parse", ref]).strip()
    if revision("HEAD") != revision(args.arm + "^{}"):
        parser.error("Checkout must match the arm's release tag")
skill = args.checkout / ".agents/skills/echoquill"
if args.arm in ("v5.1","v5.2") and not os.getenv("ECHOQUILL_NLI_MODEL"):
    parser.error(f"{args.arm} requires ECHOQUILL_NLI_MODEL")
if args.arm not in ("v5.1","v5.2"):
    os.environ.pop("ECHOQUILL_NLI_MODEL", None)
if args.arm != "plain":
    sys.path.insert(0, str(skill / "scripts"))
    from verify import form
    from render import render
    instructions = (skill / "SKILL.md").read_text(encoding="utf8")
    if args.arm == "v5.1":
        instructions = subprocess.check_output(["git", "-C", str(args.checkout), "show", "v5.0:.agents/skills/echoquill/SKILL.md"]).decode()
else:
    instructions = "Summarize meeting transcripts accurately."


def ask(prompt, schema):
    payload = {"model": args.model, "stream": False, "think": False, "format": schema,
               "options": {"temperature": 0, "seed": args.seed, "num_ctx": 8192,
                           "num_predict": 512}, "messages": [
                   {"role": "system", "content": instructions},
                   {"role": "user", "content": prompt}]}
    req = Request("http://localhost:11434/api/chat", data=json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=300) as response:
        reply = json.load(response)
    msg = reply["message"]
    return json.loads(msg.get("content") or msg.get("thinking", "")), reply["eval_count"] + reply["prompt_eval_count"]


def schema(key, item, **limits):
    return {"type": "object", "properties": {key: {"type": "array", "items": item, **limits}},
            "required": [key]}


cases = list(enumerate(json.loads((args.cases or HERE / "cases.json").read_text(encoding="utf8"))))
random.Random(args.seed).shuffle(cases)
slots = json.loads((HERE / "slots.json").read_text(encoding="utf8"))
rows = []
for case, (source, claims, gold) in cases:
    t = time.perf_counter()
    prompt = json.dumps({"transcript": source, "candidate_notes": dict(enumerate(claims))}, ensure_ascii=False)
    answer = None
    if args.task == "slots":
        question, template, gold_answer = slots[case]
        result, tokens = ask(source + "\n" + question,
                             {"type":"object","properties":{"answer":{"type":"string"}},
                              "required":["answer"]})
        answer = result["answer"].strip()
        claims = [template.format(answer)]
        selected = [0] if answer else []
        gold = [int(answer.casefold() == gold_answer.casefold())]
    else:
        choice, tokens = ask(prompt + "\nReturn the zero-based indices of ALL supported notes. Omit unsupported or superseded claims.",
                             schema("selected", {"type": "integer", "minimum": 0, "maximum": len(claims)-1}))
        selected = sorted(set(choice["selected"]))
        if any(i not in range(len(claims)) for i in selected):
            raise ValueError("Invalid candidate index")
    published = selected.copy()
    audits = []
    if args.arm != "plain" and selected:
        verdicts = []
        for i in selected:
            packet = {"source_id": "S0001", "full_transcript": source,
                      "claim": claims[i], "cited_segment": "S0001"}
            verdict, cost = ask(json.dumps(packet, ensure_ascii=False)
                                + "\nJudge this specific claim. Give a short reason grounded in S0001. "
                                "Use Supported when the transcript establishes the claim, Contradicted when it conflicts, "
                                "Insufficient for missing evidence, or Ambiguous for competing readings.",
                                {"type":"object", "properties":{
                                    "reason":{"type":"string"},
                                    "status":{"type":"string","enum":["Supported","Contradicted","Insufficient","Ambiguous"]}},
                                 "required":["reason","status"]})
            tokens += cost
            verdicts.append(verdict)
        ledger = {"version": 1, "source": "fixture.txt", "segments": [
            {"id": "S0001", "raw": source, "start": None, "end": None}]}
        draft = {"mode": "meeting", "title": "Meeting", "items": [], "corrections": []}
        for i, verdict in zip(selected, verdicts):
            item = {"kind": "context", "text": claims[i], "evidence": [{"id":"S0001","quote":source}]}
            draft["items"].append(item)
            item["review"] = form(ledger, draft, item)
            for fact in item["review"]["facts"]:
                fact.update(status=verdict["status"], sources=["S0001"], reason=verdict["reason"])
        _, body, audit = render(ledger, draft)
        published = [i for i in selected if claims[i] in body]
        if args.cases:
            flags = [i for i in published if claims[i] in body.partition("## 独立模型提示复查")[2]]
            audits.append(dict(disputed=flags, host_verdicts=[v["status"] for v in verdicts]))
        else:
            audits.append(audit)
    rows.append(dict(case=case, answer=answer, gold=gold, selected=selected, published=published,
                     seconds=time.perf_counter()-t,tokens=tokens,audits=audits))
    print(args.arm, case, published, flush=True)
args.output.write_text(json.dumps(dict(arm=args.arm, task=args.task, model=args.model, seed=args.seed, rows=rows),
                                   ensure_ascii=False, indent=2), encoding="utf8")
