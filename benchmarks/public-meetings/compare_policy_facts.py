"""Render baseline and candidate against the original and separately labeled policy minutes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HOLDOUT_HASH = "19833ef147d9702857ebe4311caf7e2f42ce114cf7af7692d639721de5531ade"


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def digest(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def policy_section(html, complete=False):
    from bs4 import BeautifulSoup
    article = BeautifulSoup(html,"html.parser").select_one("#article")
    if article is None:
        raise ValueError("Missing official meeting article")
    paragraphs = [" ".join(p.get_text(" ", strip=True).split()) for p in article.find_all("p")]
    if complete:
        return "\n".join(p for p in paragraphs if p)
    first, = [i for i,p in enumerate(paragraphs) if p.startswith("Committee Policy Actions")]
    stop, = [i for i,p in enumerate(paragraphs) if p.startswith("It was agreed that the next meeting")]
    if stop <= first:
        raise ValueError("Unexpected meeting headings")
    return "\n".join(paragraphs[first:stop + 1])


def fixtures(repo, original, html_dir, complete):
    file = repo / "benchmarks/public-meetings/policy-holdout.json"
    if hashlib.sha256(file.read_bytes()).hexdigest() != HOLDOUT_HASH:
        raise ValueError("Holdout labels modified after setup")
    old = read(original)
    manifest = read(file.with_name("manifest.json"))
    full = []
    for (src, claims, labels), row in zip(old, manifest, strict=True):
        assert digest(src) == row["sha256"] and claims == row["claims"] and labels == row["gold"]
        full.append([row["meeting"], src, list(zip(claims,labels,strict=True))])
    independent = []
    for item in read(file):
        date = item["date"]
        url = f"https://www.federalreserve.gov/monetarypolicy/fomcminutes{date}.htm"
        if html_dir:
            html = (html_dir / (date + ".html")).read_bytes()
        else:
            import requests
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            html = response.content
        independent.append([url, policy_section(html,complete), item["claims"]])
    return {"original": full, ("new_fomc_complete_minutes" if complete else "new_fomc_policy_sections"): independent}


def worker(repo, input_path):
    sys.path.insert(0,str(repo / ".agents/skills/echoquill/scripts"))
    from render import render
    from verify import form
    outcomes = {}
    for kind, cases in read(input_path).items():
        out = outcomes[kind] = []
        for meeting, source, pairs in cases:
            for text,gold in pairs:
                ledger={"version":1,"source":"minutes","segments":[{"id":"S1","raw":source,"start":None,"end":None}]}
                item={"kind":"context","text":text,"evidence":[{"id":"S1","quote":source}]}
                draft={"title":"Replay","mode":"meeting","corrections":[],"items":[item]}
                item["review"]=form(ledger,draft,item)
                for f in item["review"]["facts"]:
                    f.update(status="Supported",sources=["S1"],reason="Forced support to isolate independent verification")
                _,body,audit=render(ledger,draft)
                state=re.search(r"^### 条目 1 · context · ([A-Z]+)$",audit,re.MULTILINE)[1]
                published=f"- {text}　[S1]" in body
                assert published == (state in {"VERIFIED","CORRECTABLE"})
                typed = next((l.split(" · ",1)[0].removeprefix("- ") for l in audit.splitlines()
                              if re.match(r"^- \w+ · rule.monetary_policy ·",l)), None)
                out.append(dict(meeting=meeting, source_sha256=digest(source), claim=text,
                                gold=gold, published=published, state=state, rule=typed))
    return outcomes


def metrics(rows):
    return {"correct_in_body":sum(r["published"] and r["gold"]==1 for r in rows),
            "incorrect_in_body":sum(r["published"] and r["gold"]==0 for r in rows),
            "correct_total":sum(r["gold"]==1 for r in rows),
            "incorrect_total":sum(r["gold"]==0 for r in rows)}


def main():
    if len(sys.argv)==4 and sys.argv[1]=="--worker":
        print(json.dumps(worker(Path(sys.argv[2]).resolve(),Path(sys.argv[3]))))
        return
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("baseline","candidate","original","output"):
        p.add_argument(arg,type=Path)
    p.add_argument("--html-dir",type=Path,help="Use a local copy of the three published HTML pages")
    p.add_argument("--whole-minutes",action="store_true",help="Keep all paragraphs in the official minutes article")
    a=p.parse_args()
    if not os.environ.get("ECHOQUILL_NLI_MODEL"):
        p.error("Set ECHOQUILL_NLI_MODEL to the pinned verifier directory.")
    with tempfile.TemporaryDirectory() as tmp:
        fixture=Path(tmp)/"fixture.json"
        fixture.write_text(json.dumps(fixtures(a.candidate,a.original,a.html_dir,a.whole_minutes)),encoding="utf-8")
        results={}
        for k,repo in (("baseline",a.baseline),("candidate",a.candidate)):
            results[k]=json.loads(subprocess.check_output(
                [sys.executable,__file__,"--worker",str(repo),str(fixture)],text=True))
    summary={k:{section:metrics(rows) for section,rows in outcome.items()} for k,outcome in results.items()}
    print(json.dumps(summary,indent=2))
    with a.output.open("x",encoding="utf-8") as f:
        json.dump({"metrics":summary,"rows":results},f,indent=2,ensure_ascii=False)
        f.write("\n")


if __name__=="__main__":
    main()
