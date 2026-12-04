"""Compare complete fixture and isolated resolution via real renderers."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

MATCH = re.compile(
    r'RESOLUTION: Publish the document at https://[A-Za-z0-9./_ -]+'
    r' as FPWD at the earliest possible opportunity, aiming for [A-Za-z]+ [0-9]{1,2},'
    r' no later than [A-Za-z]+ [0-9]{1,2}\. The short name will be "[a-z0-9-]+"\.'
)
ADDED_NEGATIVE = "November 30 was the intended publication date."


def worker(repo, fixture):
    expected = json.loads((repo / "benchmarks/public-meetings/manifest.json").read_text(encoding="utf-8"))
    fixture = json.loads(fixture.read_text(encoding="utf-8"))
    if len(expected) != len(fixture):
        raise ValueError("Unexpected fixture size")
    sys.path.insert(0, str(repo / ".agents/skills/echoquill/scripts"))
    from render import render
    from verify import form

    def render_case(case, candidate, source, text, gold, followup=None):
        ledger = {"version": 1, "source": "minutes", "segments": [
            {"id": "S1", "raw": source, "start": None, "end": None}]}
        if followup:
            ledger["segments"].append({"id": "S2", "raw": followup, "start": None, "end": None})
        item = {"kind": "context", "text": text, "evidence": [{"id": "S1", "quote": source}]}
        draft = {"title": "Replay", "mode": "meeting", "corrections": [], "items": [item]}
        item["review"] = form(ledger, draft, item)
        for fact in item["review"]["facts"]:
            fact.update(status="Supported", sources=["S1"], reason="Forced approval to isolate verifier")
        _, body, audit = render(ledger, draft)
        state = re.search(r"^### 条目 1 · context · ([A-Z]+)$", audit, re.MULTILINE)[1]
        published = f"- {text}　[S1]" in body
        assert published == (state in ("VERIFIED", "CORRECTABLE"))
        return {"case": case, "candidate": candidate, "gold": gold,
                "published": published, "state": state}

    full, isolated, amended = [], [], []
    for i, ((source, claims, labels), spec) in enumerate(zip(fixture, expected, strict=True)):
        assert spec["sha256"] == hashlib.sha256(source.encode()).hexdigest()
        assert spec["claims"] == claims and spec["gold"] == labels
        for j, (text, gold) in enumerate(zip(claims, labels, strict=True)):
            full.append(render_case(i, j, source, text, gold))
        if spec["meeting"] == "W3C DID 2024-10-10":
            matches = MATCH.findall(source)
            assert len(matches) == 1
            for j, (text, gold) in enumerate(zip(claims + [ADDED_NEGATIVE], labels + [0], strict=True)):
                isolated.append(render_case(i, j, matches[0], text, gold))
            # Synthetic changes after the real evidence, deliberately not cited.
            followups = (
                "The committee later withdrew its publication decision.",
                "Next item: Extensions. Later, did-resolution was reopened.",
                "Next item: Extensions. The publication deadline is December 12.",
            )
            for variant, followup in enumerate(followups):
                for j in (0, 2):
                    amended.append(render_case(i, j, matches[0], claims[j], 0, followup) |
                                   {"variant": variant})
    assert len(full) == 18 and len(isolated) == 4 and len(amended) == 6
    return {"full_public_fixture": full, "isolated_w3c_resolution": isolated,
            "synthetic_later_changes": amended}


def counts(rows):
    return {"true_in_body": sum(r["gold"] == 1 and r["published"] for r in rows),
            "false_in_body": sum(r["gold"] == 0 and r["published"] for r in rows),
            "total": len(rows)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline", type=Path)
    p.add_argument("candidate", type=Path)
    p.add_argument("inputs", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    a = p.parse_args()
    if not os.environ.get("ECHOQUILL_NLI_MODEL"):
        p.error("Set ECHOQUILL_NLI_MODEL to the pinned v1.54 verifier directory.")
    if a.worker:
        print(json.dumps(worker(a.worker.resolve(), a.inputs.resolve())))
        return
    results = {}
    for label, repo in (("baseline", a.baseline), ("candidate", a.candidate)):
        args = [sys.executable, __file__, str(a.baseline), str(a.candidate),
                str(a.inputs), str(a.output), "--worker", str(repo)]
        results[label] = json.loads(subprocess.check_output(args, text=True))
    metrics = {label:{scope:counts(rows) for scope, rows in scopes.items()}
               for label, scopes in results.items()}
    result = {"metrics": metrics, "rows": results}
    with a.output.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2)
        out.write("\n")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
