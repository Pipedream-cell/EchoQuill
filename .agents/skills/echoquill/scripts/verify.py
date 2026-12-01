"""Prepare second-pass review forms and verify draft items before publication."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path

STATUSES = {"Supported", "Contradicted", "Insufficient", "Ambiguous"}
FIELDS = ("text", "owner", "due", "value", "scope")


def fingerprint(ledger, draft, item):
    # Bind reviews to the full context, including later reversals and corrections.
    payload = [ledger, draft["mode"], draft.get("corrections", []),
               {k: v for k, v in item.items() if k != "review"}]
    if item.get("kind") == "decision_event":
        # Removing a later revocation must also invalidate the earlier approval.
        history = [{k: v for k, v in event.items() if k != "review"}
                   for event in draft["items"] if event.get("kind") == "decision_event"
                   and event.get("decision_id") == item.get("decision_id")]
        payload.append(sorted(json.dumps(event, sort_keys=True) for event in history))
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode()).hexdigest()


def parts(field, value):
    if field != "text":
        return [value]
    return re.findall(r"[^。！？；，,;.!?]*[。！？；，,;.!?]+\s*|[^。！？；，,;.!?]+$", value)


def fields(item):
    if item.get("kind") == "decision_event":
        base = ("text", "decision_id", "event")
    else:
        base = FIELDS
    return base + ("track_id", "progress", "replaces")


def form(ledger, draft, item):
    facts = []
    for field in fields(item):
        if item.get(field):
            for span in parts(field, item[field]):
                facts.append(dict(field=field, span=span, status="Insufficient", reason="", sources=[]))
    return dict(context=fingerprint(ledger, draft, item), facts=facts)


# A closed construction: one direct instruction followed by one deferred decision.
# Full matches prevent a quoted, negated or qualified command being accepted.
PERSON = r"[\u4e00-\u9fff]{2,4}"
DAY = r"(?:下周|周|星期)[一二三四五六日天]"
DOCUMENT = r"(?:初稿|最终版本|终稿|修订稿)"
SOURCE = re.compile(fr"(?P<owner>{PERSON})，你先在(?P<due>{DAY})之前提交(?P<deliverable>{DOCUMENT})，"
                    fr"(?P<deferred>{DOCUMENT})(?:下周|周)[一二三四五六日天]再决定。?")
CLAIM = re.compile(fr"(?P<owner>{PERSON})需要在(?P<due>{DAY})之前提交(?P<deliverable>{DOCUMENT})。?")


def explicit_assignment(ledger, draft, item):
    if (item["kind"] != "action" or len(ledger["segments"]) != 1 or
            len(item["evidence"]) != 1 or draft.get("corrections")):
        return None
    source = SOURCE.fullmatch(ledger["segments"][0]["raw"])
    claim = CLAIM.fullmatch(item["text"])
    if not source or not claim or item["evidence"][0]["quote"].rstrip("。") != source[0].rstrip("。"):
        return None
    if source["deliverable"] == source["deferred"]:
        return None
    facts = []
    accepted = True
    result = item.copy()
    for field in ("owner", "due", "deliverable"):
        values = [claim[field]]
        if field != "deliverable" and item.get(field) and item[field] != claim[field]:
            values.append(item[field])
        for value in values:
            status = "Supported" if value == source[field] else "Contradicted"
            reason = "直接指令明确指定“" + source[field] + "”"
            if status == "Contradicted":
                if field == "deliverable" and value == source["deferred"]:
                    result["text"] = item["text"][:claim.start(field)] + source[field] + item["text"][claim.end(field):]
                    reason += "；已替换交付物，另一版本尚待决定"
                else:
                    accepted = False
            facts.append((field, value, status, reason, [item["evidence"][0]["id"]]))
    return result if accepted else None, facts


def review_item(ledger, draft, item):
    automatic = None if any(k in item for k in ("track_id", "progress", "replaces")) else explicit_assignment(ledger, draft, item)
    if automatic is not None:
        return automatic
    review = item.get("review") or {}
    if review.get("context") != fingerprint(ledger, draft, item):
        return None, [("item", item["text"], "Insufficient", "缺少当前草稿与来源的复核记录", [])]
    cited = {p["id"] for p in item["evidence"]}
    covered = {field: "" for field in fields(item) if item.get(field)}
    findings = []
    accepted = True
    for fact in review["facts"]:
        field, span, status = (fact[k] for k in ("field", "span", "status"))
        ids = fact["sources"]
        if (field not in covered or not isinstance(span, str) or not span.strip() or
                status not in STATUSES or not isinstance(ids, list) or not set(ids) <= cited):
            raise ValueError("事实复核字段、状态或引文编号无效")
        reason = fact["reason"].strip()
        if status == "Supported" and (not ids or not reason):
            status, reason = "Insufficient", "缺少事实依据或解释"
        covered[field] += span
        findings.append((field, span, status, reason, ids))
        accepted &= status == "Supported"
    for field, spans in covered.items():
        if spans != item[field]:
            findings.append((field, item[field], "Insufficient", "逐项复核未完整覆盖字段", []))
            accepted = False
    return item if accepted else None, findings


def verify(ledger, draft, item):
    from nli import APPROVAL, amount
    accepted, findings = review_item(ledger, draft, item)
    cited = {p["id"] for p in item["evidence"]}
    rows = [r for r in ledger["segments"] if r["id"] in cited]
    conflicts = [r for r in rows if r.get("second_pass", {}).get("status") == "disagree"]
    if conflicts:
        for row in conflicts:
            readings = row["raw"] + " / " + row["second_pass"].get("text", "")
            findings.append(("asr.readings", item["text"], "Ambiguous", readings, [row["id"]]))
        return accepted, findings

    # A single unqualified approval in the entire record permits one exact-source repair.
    if (len(rows) == len(ledger["segments"]) == 1 and not draft.get("corrections")
            and item["kind"] in {"context", "decision"}
            and not any(item.get(k) for k in fields(item) if k != "text")
            and (accepted is not None or (
                item.get("review", {}).get("context") == fingerprint(ledger, draft, item)
                and findings and all(f[0] == "text" for f in findings)
                and any(f[2] == "Contradicted" for f in findings)))):
        source = rows[0]["raw"].strip()
        actual, proposed = APPROVAL.fullmatch(source), APPROVAL.fullmatch(item["text"].strip())
        if (actual and proposed and amount(actual) != amount(proposed)
                and len(item["evidence"]) == 1 and item["evidence"][0]["quote"].strip() == source):
            candidate = dict(item, text=source)
            # Recheck the complete replacement against the original approved statement.
            if APPROVAL.fullmatch(candidate["text"]) and candidate["text"] == rows[0]["raw"].strip():
                accepted = candidate
                findings.append(("repair.amount", source, "Supported", "已按完整批准原话重验", [rows[0]["id"]]))
    if accepted is not None and accepted["text"] != item["text"] and not any(
            f[0] == "repair.amount" for f in findings):
        rechecked = explicit_assignment(ledger, draft, accepted)
        if not rechecked or not rechecked[0] or any(f[2] != "Supported" for f in rechecked[1]):
            return None, findings
        findings.extend(rechecked[1])
    directory = os.environ.get("ECHOQUILL_NLI_MODEL")
    if accepted is not None and directory:
        from nli import gate
        return gate(directory, ledger, accepted, findings)
    return accepted, findings


def review_state(item, findings):
    # Compatibility for historical replay scripts. New consumers pass the original
    # item to disposition so that a withheld critical fact keeps its importance.
    from review_policy import disposition
    return disposition(item, item, findings) if item is not None else "UNSUPPORTED"


def main():
    parser = argparse.ArgumentParser(description="生成供宿主逐事实复核的草稿，原文件保留")
    for name in ("ledger", "draft", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    ledger, draft = (json.loads(p.read_text(encoding="utf-8-sig")) for p in (args.ledger, args.draft))
    for item in draft["items"]:
        item["review"] = form(ledger, draft, item)
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(draft, out, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
