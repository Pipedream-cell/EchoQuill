"""Compare the local shared-scope baseline with the saved-HTML agenda candidate."""
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def fixtures(candidate, local):
    sys.path.insert(0,str(candidate/".agents/skills/echoquill/scripts"))
    from prepare import prepare
    root=candidate/"benchmarks/public-meetings"
    result={}
    for sheet,folder,key in (("css-workflow-holdout.json","css-source","earlier_full_css"),
                             ("css-scope-extra.json","css-extra","new_full_css")):
        cases=result[key]=[]
        for r in read(root/sheet):
            day=r["date"]
            url=f"https://www.w3.org/{day[:4]}/{day[4:6]}/{day[6:]}-css-minutes.html#{r['anchor']}"
            local_path=local/folder/(day+".html")
            ledger=prepare(local_path,SimpleNamespace(w3c_css_agenda=True,reference=[]))
            cite, = [x["id"] for x in ledger["segments"] if x["agenda"]["anchor"]==r["anchor"]]
            cases.append(dict(source=url,ledger=ledger,cite=cite,claims=r["claims"]))
    key_case=next(c for c in result["new_full_css"] if c["source"].endswith("#7c54"))
    result["masonry_subdecision"]=[dict(key_case,claims=[
        ["Remaining discussion of issue #12803 was sent back to the issue tracker.",1],
        ["The working group resolved that masonry must re-use grid-auto-flow.",0],
        ["Remaining discussion of issue #12804 was sent back to the issue tracker.",0]])]
    return result


def worker(repo,input_path):
    sys.path.insert(0,str(repo/".agents/skills/echoquill/scripts"))
    from render import render
    from verify import form
    result={}
    for name,cases in read(input_path).items():
        out=result[name]=[]
        for case in cases:
            ledger=deepcopy(case["ledger"])
            cite=case["cite"]
            raw=next(x["raw"] for x in ledger["segments"] if x["id"]==cite)
            items=[dict(kind="context",text=text,evidence=[dict(id=cite,quote=raw)])
                   for text,_ in case["claims"]]
            draft=dict(title="Public meeting replay",mode="meeting",items=items,corrections=[])
            for item in items:
                item["review"]=form(ledger,draft,item)
                for fact in item["review"]["facts"]:
                    fact.update(status="Supported",sources=[cite],reason="Fixed upstream approval")
            _,body,audit=render(ledger,draft)
            chunks=re.split(r'^### 条目 (\d+) · context · ([A-Z]+)$',audit,flags=re.M)
            outcomes={int(chunks[j]):(chunks[j+1],chunks[j+2]) for j in range(1,len(chunks),3)}
            for i,(text,gold) in enumerate(case["claims"],1):
                state, checks=outcomes[i]
                qualifies=f"- {text}　[{cite}]" in body
                assert qualifies==(state in {"VERIFIED","CORRECTABLE"})
                out.append(dict(source=case["source"],claim=text,gold=gold,published=qualifies,state=state,
                                bounded="evidence.css_window" in checks,
                                workflow="Supported · rule.css_workflow" in checks))
    return result


def metrics(out):
    return dict(correct=sum(bool(r["gold"]) and r["published"] for r in out),
                false=sum(not r["gold"] and r["published"] for r in out),
                true_total=sum(r["gold"] for r in out), false_total=sum(not r["gold"] for r in out),
                critical=sum(r["state"]=="CRITICAL" for r in out))


def main():
    if len(sys.argv)==4 and sys.argv[1]=="--worker":
        print(json.dumps(worker(Path(sys.argv[2]).resolve(),Path(sys.argv[3]))))
        return
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("baseline","candidate","local_html_parent","output"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    if not os.getenv("ECHOQUILL_NLI_MODEL"):
        p.error("Set ECHOQUILL_NLI_MODEL")
    with TemporaryDirectory() as tmp:
        inputs=Path(tmp)/"cases.json"
        inputs.write_text(json.dumps(fixtures(a.candidate,a.local_html_parent)),encoding="utf-8")
        rows={}
        for name,repo in (("previous",a.baseline),("new",a.candidate)):
            rows[name]=json.loads(subprocess.check_output(
                [sys.executable,__file__,"--worker",str(repo),str(inputs)],text=True))
    summary={name:{suite:metrics(out) for suite,out in cases.items()} for name,cases in rows.items()}
    print(json.dumps(summary,indent=2))
    for name,t in rows["new"].items():
        for x in t:
            if x["gold"]:
                print(name,x["state"],"shortened="+str(x["bounded"]),x["claim"])
    with a.output.open("x",encoding="utf-8") as f:
        json.dump(dict(metrics=summary,rows=rows),f,indent=2,ensure_ascii=False)
        f.write("\n")


if __name__=="__main__":
    main()
