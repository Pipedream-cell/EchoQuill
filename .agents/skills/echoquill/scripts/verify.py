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
    accepted, findings = review_item(ledger, draft, item)
    directory = os.environ.get("ECHOQUILL_NLI_MODEL")
    if accepted is not None and directory:
        from nli import gate
        return gate(directory, ledger, accepted, findings)
    return accepted, findings


# Keep explicit quantities, dates and commitments visible even when a host
# files them under background. The item kind is the primary routing signal.
PRIORITY_DETAIL = re.compile(
    r"\d|[$€£¥￥%]|\b(?:percent|dollars?|yuan|million|billion|quarter|half|deadline|"
    r"today|tomorrow|yesterday|monday|tuesday|wednesday|thursday|friday|saturday|sunday|"
    r"approved?|adopted|decided|resolved|cancelled|revoked|assigned)\b|"
    r"百分之|[零〇一二两三四五六七八九十百千万亿]+(?:元|月|日|年|点|份|万|亿)|"
    r"(?:星期|周)[一二三四五六日天]|明天|今天|截止|批准|决定|撤回|取消|负责人", re.I)


def review_state(item, findings):
    if item is None:
        return "REJECTED"
    issues = [(field, status) for field, _, status, _, _ in findings
              if field.startswith(("nli.", "temporal.")) and status != "Supported"]
    if not issues:
        return "VERIFIED"
    if (item["kind"] == "context"
            and not any(item.get(field) for field in fields(item) if field != "text")
            and not PRIORITY_DETAIL.search(item["text"])
            and all(field.startswith("nli.") and status == "Insufficient" for field, status in issues)):
        return "INCONCLUSIVE"
    return "DISPUTED"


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
