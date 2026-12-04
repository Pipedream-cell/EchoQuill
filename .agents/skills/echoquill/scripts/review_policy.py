"""Route evidence findings without promoting uncertain claims to formal notes."""
import re

PRIORITY = re.compile(
    r"\d|[$€£¥￥%]|\b(?:budget|owner|deadline|approved?|assigned|quarter|percent|"
    r"monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b|"
    r"预算|金额|负责人|截止|批准|撤回|取消|(?:星期|周)[一二三四五六日天]", re.I)


def important(item):
    return (item.get("kind") not in {"context", "concept", "example", "open"}
            or any(item.get(k) for k in ("owner", "due", "value", "progress", "track_id"))
            or bool(PRIORITY.search(item["text"])) or bool(re.search(r"[万亿元]", item["text"])))


def disposition(original, checked, findings):
    issues = [(field, status) for field, _, status, _, _ in findings if status != "Supported"]
    unresolved = [(f, s) for f, s in issues if f.startswith(("nli.", "temporal.", "asr."))]
    if (unresolved == [("nli.focus", "Insufficient")]
            and any(f == "nli.context" and s == "Supported" for f, _, s, _, _ in findings)):
        unresolved = []
    date_proof = next((s for f, _, s, _, _ in findings if f == "rule.publication_date"), None)
    if date_proof == "Supported":
        # An exact, complete source proves the field when the model abstains.
        # Contradiction, Unassessed, timeline and ASR findings still block.
        unresolved = [(f, s) for f, s in unresolved
                      if not (f.startswith("nli.") and s == "Insufficient")]
    elif date_proof == "Contradicted":
        unresolved.append(("rule.publication_date", "Contradicted"))
    if checked is not None and not unresolved:
        return "CORRECTABLE" if original["text"] != checked["text"] else "VERIFIED"
    conflicts = unresolved if checked is not None else issues
    if any(s in {"Ambiguous", "Contradicted", "Unassessed"} for _, s in conflicts):
        return "CRITICAL" if important(original) else "AMBIGUOUS"
    if checked is not None and unresolved and important(original):
        return "CRITICAL"
    return "UNSUPPORTED"


def alert_key(item, findings):
    for field, _, status, reason, ids in findings:
        if status != "Supported" and field.startswith(("asr.", "temporal.")):
            return (field, tuple(ids), reason)
    for field, _, status, _, ids in findings:
        if field in {"budget", "owner", "due"} and status != "Supported" and ids:
            return (field, tuple(ids), tuple(p["quote"] for p in item["evidence"]))
    return (item["text"], tuple(p["id"] for p in item["evidence"]))
