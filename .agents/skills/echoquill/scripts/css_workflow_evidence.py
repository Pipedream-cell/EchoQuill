"""Narrow evidence for two CSS Working Group procedure facts."""
import re

SPEAKER = r"[A-Za-z][A-Za-z0-9_-]{0,39}"
URL_OR_SLUG = r"(?:https://\s*github\.com/\s*w3c/\s*csswg-drafts/\s*issues/\s*|w3c/\s*csswg-drafts#)"
ISSUE = re.compile(r"<github-bot> OK, I'll post this discussion to " + URL_OR_SLUG
                   + r"(?P<id>[1-9][0-9]{0,7})\s*\.", re.I)
BOUNDARY = re.compile(r"github-bot, (?:end topic\b|take up\b|subtopic\b)", re.I)
RETURN = re.compile(
    rf"(?<![\w<]){SPEAKER}: (?P<action>we're over time, take it back to the issue"
    r"|we'll (?:go back to the issue|take (?:it|this|that) back to (?:the )?issue)"
    r"|(?:so )?let's take (?:it|this|that) back to (?:the )?issue)"
    r"(?=\s*(?:[.,!?…]|then\b)|\s+github-bot,|\s*$)", re.I,
)
PROCEDURE_SWITCH = re.compile(
    r"\b(?:revok\w*|rescind\w*|retract\w*|supersed\w*|reopen\w*|"
    r"cancel\w*|withdraw\w*|withdr[ae]w\w*|revers\w*|instead|"
    r"do not (?:publish|return|take)|don't (?:publish|return|take)|"
    r"not (?:yet approved|(?:to )?send (?:it|this|that) back)|never approved)\b", re.I,
)
ISSUE_CLAIM = re.compile(
    r"(?:The discussion|Discussion) of issue #(?P<id>[1-9][0-9]{0,7}) was sent back to the issue tracker\.",
    re.I,
)
FONT_CLAIM = "discussion of the font-sizing issue was sent back to the issue tracker."
STYLE_TOPIC = re.compile(r"^\[css-[a-z0-9-]+\](?:\[css-[a-z0-9-]+\])*[: ]+[^\n<>]{4,300}$", re.I)
WD_NOTE = re.compile(
    r"\bRESOLUTION: (?P<action>Publish (?:a )?new (?:WD|Working Draft) of "
    r"(?P<doc>[A-Za-z0-9][A-Za-z0-9-]*(?: [A-Z0-9][A-Za-z0-9-]*){0,6}))"
    rf"(?=\s*(?:$|[.\n<]|(?:{SPEAKER}:|github-bot,)))"
)
DOC = r"[A-Za-z0-9][A-Za-z0-9 -]{0,100}"
WD_CLAIMS = (
    re.compile(rf"(?P<doc>{DOC}) was approved for a new working draft\.", re.I),
    re.compile(rf"The group resolved to publish a new Working Draft of (?P<doc>{DOC})\.", re.I),
)
OBJECTIONS = re.compile(r"\bobjections(?: to (?:publish(?:ing| the draft)?|republish(?:ing)?))?\?", re.I)
QUOTED = re.compile(r"\b(?:quoted|hypothetical|example|mock resolution)\b", re.I)


def document(value):
    parts = re.findall(r"[a-z0-9]+", value.lower())
    if parts[:1] == ["css"]:
        parts = parts[1:]
    return tuple(parts)


def index_of_proof(rows, proof):
    found = [i for i, row in enumerate(rows) if row["id"] == proof.get("id")]
    if len(found) != 1:
        return None
    i = found[0]
    raw = rows[i]["raw"]
    quote = proof.get("quote", "")
    if not quote or raw.count(quote) != 1:
        return None
    start = raw.index(quote)
    return i, start, start + len(quote)


def actual_resolution(raw, m):
    # A bare word RESOLUTION inside a quotation or a proposed action is not a vote.
    before = raw[:m.start()]
    local = before[-420:]
    if ("\x60\x60\x60" in local or "~~~" in local or QUOTED.search(local)
            or local.rstrip().endswith(('"', "'", "“", "> quoted:"))):
        return False
    action = re.escape(m["action"])
    paired = re.search(r"\bProposed(?: resolution)?:\s+" + action + r"\s*[.…]?\s*$", local, re.I)
    objections = list(OBJECTIONS.finditer(local))
    if paired:
        return True
    if not objections:
        return False
    bridge = local[objections[-1].end():].strip()
    # A short scribe note is permitted, but any voiced objection or conditional
    # response between the call and resolution keeps the structured path out.
    return bool(not bridge or re.fullmatch(r"<[\w-]+> \[[^\[\]]{1,140}\]", bridge)) and not PROCEDURE_SWITCH.search(bridge)


def css_workflow_finding(ledger, item):
    if (item.get("kind") != "context" or len(item.get("evidence", [])) != 1
            or any(k in item for k in ("owner", "due", "track_id", "progress", "replaces"))):
        return None
    rows = ledger["segments"]
    if any(r.get("second_pass", {}).get("status") == "disagree" for r in rows):
        return None
    positions = index_of_proof(rows, item["evidence"][0])
    if not positions:
        return None
    index, start, stop = positions
    row = rows[index]
    raw = row["raw"]
    if raw.count("```") or raw.count("~~~"):
        return None

    def supported(reason):
        return ("rule.css_workflow", item["text"], "Supported", reason, [row["id"]])

    def rest_after(pos):
        return " ".join([raw[pos:], *(r["raw"] for r in rows[index+1:])])

    text = item["text"]
    exact_issue = ISSUE_CLAIM.fullmatch(text)
    if exact_issue or text.lower() == FONT_CLAIM:
        anchors = list(ISSUE.finditer(raw))
        if len(anchors) != 1:
            return None
        anchor = anchors[0]
        if exact_issue and anchor["id"] != exact_issue["id"]:
            return None
        heading = " ".join(raw[:anchor.start()].split())
        if start != 0 or not STYLE_TOPIC.fullmatch(heading):
            return None
        if not exact_issue and not re.search(r"\bdefault font-size\b", heading, re.I):
            return None
        bounds = BOUNDARY.search(raw, anchor.end())
        if not bounds or bounds.end() > stop:
            return None
        section = raw[anchor.end():bounds.start()]
        closures = list(RETURN.finditer(section))
        if len(closures) != 1 or re.search(r"\bRESOLUTION:", section):
            return None
        after_handoff = section[closures[0].end():]
        if PROCEDURE_SWITCH.search(after_handoff) or re.match(
                r"\s*[,.;…]*\s*(?:then\s*,?\s*)?(?:only if|if|provided that)\b", after_handoff, re.I):
            return None
        tail = rest_after(bounds.end())
        same_issue = re.compile(r"(?:" + URL_OR_SLUG + r"|(?<![\w])#)"
                                + re.escape(anchor["id"]) + r"(?!\d)", re.I)
        if PROCEDURE_SWITCH.search(tail) or same_issue.search(tail):
            return None
        return supported(f"原议题 #{anchor['id']} 与明确退回指令同属一个已结束的议题。")

    claim = next((m for pattern in WD_CLAIMS if (m := pattern.fullmatch(text))), None)
    if claim is None:
        return None
    expected = document(claim["doc"])
    matches = [(i, m) for i,r in enumerate(rows) for m in WD_NOTE.finditer(r["raw"])
               if document(m["doc"]) == expected]
    if not expected or len(matches) != 1:
        return None
    i,m = matches[0]
    if i != index or not start <= m.start() < m.end() <= stop or not actual_resolution(raw,m):
        return None
    tail=rest_after(m.end())
    if PROCEDURE_SWITCH.search(tail):
        return None
    # Other documents may be discussed, but a later formal outcome for this
    # document makes the single-resolution interpretation unsafe.
    for record in re.finditer(r"\bRESOLUTION:\s*([^\n<>]{1,220})", tail, re.I):
        words = document(record[1])
        if any(words[j:j+len(expected)] == expected for j in range(len(words))):
            return None
    return supported("正式决议只授权发布新版 Working Draft，不证明已经发布或升级为 Recommendation。")
