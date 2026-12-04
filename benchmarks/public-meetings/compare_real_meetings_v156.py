"""Three-way replay of public minutes, with forced and recorded upstream reviews."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

PUBLISHED = {"v1.54":"f9f925fc8f417541e5c268149ec4e7e31e76a02c",
             "v1.55":"9909c38c97f91c3dc7b6bd8b34ceeec584ada223"}
TAG_FIELDS = {"Supported", "Contradicted", "Ambiguous", "Insufficient"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def flat(node):
    return " ".join(node.get_text(" ",strip=True).split())


def document(url, date, local, kind):
    from bs4 import BeautifulSoup
    p = Path(local) / kind / (date + ".html") if local else None
    if p is not None and p.exists():
        html=p.read_bytes()
    else:
        import requests
        r=requests.get(url,timeout=40)
        r.raise_for_status()
        html=r.content
    return BeautifulSoup(html,"html.parser")


def make_case(label, source, claims, cite=0, reviews=None):
    if reviews is None:
        reviews = ["Supported"]*len(claims)
    if len(claims)!=len(reviews) or not source[cite]:
        raise ValueError("Invalid fixture shape")
    return dict(label=label,text=source,cite=cite,
                claims=[dict(text=c,gold=g,review=v) for (c,g),v in zip(claims,reviews,strict=True)])


def fixtures(repo, original, local, include_scope_extra=False):
    root=repo/"benchmarks/public-meetings"
    frozen=read(original)
    manifests=read(root/"manifest.json")
    archival=read(root/"v5.0.json")
    assert archival["model"] == "qwen3-vl:4b" and archival["seed"] == 51
    archive={r["case"]:r for r in archival["rows"]}
    orig, recorded, fed, boundary, css, css_full = ([] for _ in range(6))
    for i,((source,claims,gold),m) in enumerate(zip(frozen,manifests,strict=True)):
        assert sha(source)==m["sha256"] and claims==m["claims"] and gold==m["gold"]
        orig.append(make_case(m["url"],[source],list(zip(claims,gold,strict=True))))
        r=archive[i]
        assert r["gold"]==gold and r["selected"]==list(range(len(claims)))
        reviews=r["audits"][0]["host_verdicts"]
        assert set(reviews)<=TAG_FIELDS
        recorded.append(make_case(m["url"],[source],list(zip(claims,gold,strict=True)),reviews=reviews))
    for filename,out in (("policy-holdout.json",fed),("real-meeting-boundaries-v1.56.json",boundary)):
        for r in read(root/filename):
            d=r["date"]; u=f"https://www.federalreserve.gov/monetarypolicy/fomcminutes{d}.htm"
            soup=document(u,d,local,"fomc-source"); article=soup.select_one("#article")
            text="\n".join(flat(p) for p in article.find_all("p") if flat(p))
            assert "Committee Policy Actions" in text and "Voting against this action:" in text
            out.append(make_case(u,[text],r["claims"]))
    def css_cases(manifest, folder):
        agenda, complete_agenda = [], []
        for r in read(root/manifest):
            d=r["date"]; u=f"https://www.w3.org/{d[:4]}/{d[4:6]}/{d[6:]}-css-minutes.html"; anchor=r["anchor"]
            doc=document(u,d,local,folder)
            selected=doc.find(id=anchor).find_parent("section")
            assert selected is not None
            label=f"{u}#{anchor}"
            agenda.append(make_case(label,[flat(selected)],r["claims"]))
            complete=[section for section in selected.parent.find_all("section",recursive=False)
                      if section.find(["h2","h3","h4"]) and flat(section.find(["h2","h3","h4"])).lower()
                      not in {"end","summary of resolutions","topics","meeting minutes"}]
            if selected not in complete:
                raise ValueError("Cannot find the selected scope in the full CSS meeting")
            complete_agenda.append(make_case(label,[flat(section) for section in complete],r["claims"],cite=complete.index(selected)))
        return agenda, complete_agenda
    css, css_full = css_cases("css-workflow-holdout.json", "css-source")
    result = {"original_stress":orig,"original_recorded_host":recorded,"fomc_complete":fed,
            "fomc_boundary_complete":boundary,"css_agenda":css,"css_full_agenda_context":css_full}
    if include_scope_extra:
        _, result["css_new_complete_scope"] = css_cases("css-scope-extra.json", "css-extra")
    return result


def worker(repo,input_file):
    sys.path.insert(0,str(repo / ".agents/skills/echoquill/scripts"))
    from render import render
    from verify import form
    result={}
    for suite, cases in read(input_file).items():
        rows=result[suite]=[]
        for case in cases:
            parts=case["text"]
            ledger={"version":1,"source":"public meeting", "segments":[
                {"id":f"S{i+1}","raw":part,"start":None,"end":None} for i,part in enumerate(parts)]}
            idx=case["cite"]
            cited=ledger["segments"][idx]["id"]
            items=[{"kind":"context","text":x["text"],"evidence":[{"id":cited,"quote":parts[idx]}]}
                   for x in case["claims"]]
            draft={"title":"Public minutes replay","mode":"meeting","corrections":[],"items":items}
            for item, data in zip(items,case["claims"],strict=True):
                item["review"]=form(ledger,draft,item)
                for fact in item["review"]["facts"]:
                    fact.update(status=data["review"],sources=[cited],reason="Fixed host review for version replay")
            _,body,audit=render(ledger,draft)
            states=dict((int(i),s) for i,s in re.findall(r"^### 条目 (\d+) · context · ([A-Z]+)$",audit,re.M))
            assert len(states)==len(items)
            for i, data in enumerate(case["claims"],1):
                got=f"- {data['text']}　[{cited}]" in body
                assert got==(states[i] in {"VERIFIED","CORRECTABLE"})
                rows.append(dict(case=case["label"],source_sha256=sha("\n".join(parts)),
                                 evidence_sha256=sha(parts[idx]),segments=len(parts),
                                 claim=data["text"],gold=data["gold"],host=data["review"],
                                 state=states[i],published=got))
    return result


def score(rows):
    return dict(correct=sum(r["gold"] and r["published"] for r in rows),
                false=sum(not r["gold"] and r["published"] for r in rows),
                n_true=sum(r["gold"] for r in rows), n_false=sum(not r["gold"] for r in rows),
                critical=sum(r["state"]=="CRITICAL" for r in rows),
                critical_true=sum(r["gold"] and r["state"]=="CRITICAL" for r in rows),
                host_supported_true=sum(r["gold"] and r["host"]=="Supported" for r in rows),
                states=dict(Counter(r["state"] for r in rows)))


def main():
    if len(sys.argv)==4 and sys.argv[1]=="--worker":
        print(json.dumps(worker(Path(sys.argv[2]).resolve(),Path(sys.argv[3]))))
        return
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("v154","v155","v156","original_fixture","output"):
        p.add_argument(name,type=Path)
    p.add_argument("--local-html",type=Path,help="Optional parent of fomc-source/ and css-source/ HTML caches")
    p.add_argument("--scope-extra", action="store_true", help="Replay independent, additional W3C agenda variants")
    a=p.parse_args()
    if not os.environ.get("ECHOQUILL_NLI_MODEL"):
        p.error("Set ECHOQUILL_NLI_MODEL to the same pinned verifier directory for all three versions")
    results={}
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"fixture.json"
        path.write_text(json.dumps(fixtures(a.v156,a.original_fixture,a.local_html,a.scope_extra)),encoding="utf-8")
        for version,repo in (("v1.54",a.v154),("v1.55",a.v155),("v1.56",a.v156)):
            head=subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip()
            if version in PUBLISHED and head!=PUBLISHED[version]:
                raise ValueError(f"{version} requires the published commit")
            if version in PUBLISHED and subprocess.check_output(
                    ["git","-C",str(repo),"status","--porcelain","--untracked-files=no"],text=True).strip():
                raise ValueError(f"{version} baseline checkout has tracked modifications")
            results[version]=json.loads(subprocess.check_output(
                [sys.executable,__file__,"--worker",str(repo),str(path)],text=True))
    metrics={suite:{version:score(case[suite]) for version,case in results.items()}
             for suite in results["v1.54"]}
    for suite, arms in metrics.items():
        print(suite, {v:(r["correct"],r["false"],r["critical"],r["n_true"],r["n_false"])
                      for v,r in arms.items()},flush=True)
    with a.output.open("x", encoding="utf-8") as f:
        json.dump(dict(metrics=metrics,rows=results),f,ensure_ascii=False,indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
