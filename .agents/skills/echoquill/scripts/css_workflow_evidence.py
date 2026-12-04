"""Narrow evidence for two CSS Working Group procedure facts."""
from dataclasses import dataclass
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


# Use only recognizable scribe identities, not generic terms like "issue" or
# "draft". A unique issue hook at the head of a later record establishes a
# separate scope; an explicit cross-reference can still bring the old topic back.
ISSUE_REFERENCE = re.compile(r"(?:" + URL_OR_SLUG + r"|(?<![\w])#)([1-9][0-9]{0,7})(?!\d)", re.I)
LEADING_ISSUE = re.compile(r"^\s*(?:" + URL_OR_SLUG + r")([1-9][0-9]{0,7})(?=\s|$)", re.I)
TOPIC_TAG = re.compile(r"^\s*((?:\[[a-zA-Z0-9?][a-zA-Z0-9? _-]{0,48}\]\s*){1,4})")
WITHDRAWAL = re.compile(
    r"\b(?:revok\w*|rescind\w*|retract\w*|supersed\w*|reopen\w*|"
    r"cancel\w*|withdraw\w*|withdr[ae]w\w*|revers\w*|"
    r"overturn\w*|revisit\w*|abandon\w*|scrap\w*|invalidat\w*|"
    r"(?:replac\w*|postpon\w*|defer\w*|delay\w*|dropp\w*)\s+"
    r"(?:the |this |that |our |its |earlier |previous )*(?:decision|resolution|proposal|draft|publication|it|that)|"
    r"hold off|set (?:it |that )?aside|"
    r"no longer (?:going ahead|approved|stands)|not going ahead|"
    r"no longer (?:publish|send|return)|change(?:d)? (?:the |that |our )?(?:decision|resolution|plan)"
    r"|not (?:going to |to )?(?:publish|send|return|take|approve)|"
    r"do not (?:publish|return|take)|don't (?:publish|return|take)|never approved)\b"
    r"|撤销|撤回|取消|推迟|改为|取代|重开",
    re.I,
)
FORMAL = re.compile(r"\b(?:RESOLUTION|RESOLVED):\s*([^\n<>]{1,250})", re.I)
ACTUAL_PUBLICATION = re.compile(r"\b(?:published|went live|Recommendation|Candidate Recommendation)\b", re.I)
EARLIER_TOPIC = re.compile(r"\b(?:preceding|previous|earlier|prior|above) (?:agenda |publication )?"
                           r"(?:item|topic|decision|resolution|proposal)\b", re.I)


@dataclass(frozen=True)
class ScopedCssEvidence:
    claim: str
    source_id: str
    reason: str
    conflicts: tuple

    def finding(self):
        if self.conflicts:
            return None
        return ("rule.css_workflow", self.claim, "Supported", self.reason, [self.source_id])


def ordered_mentions(text, wanted):
    words = document(text)
    return bool(wanted) and any(words[j:j+len(wanted)] == wanted
                                for j in range(len(words)-len(wanted)+1))


def explicit_agenda(raw):
    """Only signatures that give us the topic, not an arbitrary paragraph split."""
    text = " ".join(raw.split())
    lead = LEADING_ISSUE.match(text)
    if lead and re.search(r"\bgithub:\s*" + URL_OR_SLUG + re.escape(lead[1]) + r"(?!\d)",
                          text[:280], re.I):
        return lead[1], ()
    tag = TOPIC_TAG.match(text)
    anchors = list(ISSUE.finditer(text))
    if len(anchors) == 1 and 4 <= anchors[0].start() <= 300:
        heading = text[:anchors[0].start()].strip()
        # An ordinary short scribe heading plus the explicit bot-posted issue
        # link also identifies the agenda (some headings have no [css-*] tag).
        if (heading and not re.search(r"[<>]|https?://|\b(?:RESOLUTION|PROPOSED):", heading, re.I)
                and not QUOTED.search(heading) and not re.match(rf"^{SPEAKER}:\s", heading)):
            return anchors[0]["id"], tuple(document(t) for t in re.findall(
                r"\[([^]]+)\]", tag[1] if tag else ""))
    return None


TRAILING_BOT = re.compile(
    r"\s*github-bot, (?:end topic|take up " + URL_OR_SLUG +
    r"(?P<next_issue>[1-9][0-9]{0,7}))\s*$", re.I,
)


def conflicts_after(rows, index, end, item, *, issue=None, expected=()):
    conflicts = []
    # Do not classify a suffix inside the cited row as a different record. If it
    # contains an apparent correction without an identified object, retain review.
    slices = [(rows[index], rows[index]["raw"][end:], False)]
    slices += [(row, row["raw"], True) for row in rows[index+1:]]
    for row, raw, later_row in slices:
        if not raw.strip():
            continue
        marker = TRAILING_BOT.search(raw)
        text = raw[:marker.start()] if marker else raw
        reopened_by_bot = bool(issue and marker and marker["next_issue"] == issue)
        agenda = explicit_agenda(text) if later_row else None
        strong_changes = list(WITHDRAWAL.finditer(text))
        change = PROCEDURE_SWITCH.search(text) or bool(strong_changes)
        points_back = any(EARLIER_TOPIC.search(text[max(0,m.start()-120):m.end()+120])
                          for m in strong_changes)
        same_issue = bool(issue and issue in ISSUE_REFERENCE.findall(text))
        same_doc = bool(expected and ordered_mentions(text, expected))
        family = tuple(part for part in expected if not part.isdecimal())
        # A later section about the same spec family may omit the level. Avoid
        # declaring it unrelated on the strength of a different issue number.
        same_family = bool(agenda and family and any(tag[:len(family)] == family
                                                   for tag in agenda[1]))
        later_formal = bool(expected and any(ordered_mentions(m[1], expected)
                                             for m in FORMAL.finditer(text)))
        if reopened_by_bot or same_issue:
            reason = f"后文再次指向原议题 #{issue}；须核对是否重开或更改。"
        elif later_formal:
            reason = "后文有同一文档的正式记录，须核对原草案状态是否仍适用。"
        elif same_doc and (strong_changes or ACTUAL_PUBLICATION.search(text)):
            reason = "后文再次指向同一文档并涉及改动或发布状态。"
        elif change and (agenda is None or points_back or (same_family and strong_changes)):
            reason = "后文可能更改原决定，但无法确认改动属于其他议题。"
        else:
            # Generic revision wording inside a positively identified distinct
            # agenda is not a change to the current issue/document.
            continue
        conflicts.append(("temporal.css_scope", item["text"], "Ambiguous", reason, [row["id"]]))
    return tuple(conflicts)


def css_workflow_scope(ledger, item):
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
        # Include the transition itself so the next agenda's new ID is not
        # mistaken for a follow-up to the cited agenda.
        conflicts = conflicts_after(rows, index, bounds.start(), item, issue=anchor["id"])
        return ScopedCssEvidence(text, row["id"],
            f"原议题 #{anchor['id']} 与明确退回指令同属一个已结束的议题。", conflicts)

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
    conflicts = conflicts_after(rows, index, m.end(), item, expected=expected)
    return ScopedCssEvidence(text, row["id"],
        "正式决议只授权发布新版 Working Draft，不证明已经发布或升级为 Recommendation。", conflicts)


def css_workflow_finding(ledger, item):
    scoped = css_workflow_scope(ledger, item)
    return scoped.finding() if scoped is not None else None
