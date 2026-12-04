"""Narrow evidence for two CSS Working Group procedure facts."""
from dataclasses import dataclass
import re

from css_agenda_import import imported_agenda

SPEAKER = r"[A-Za-z][A-Za-z0-9_-]{0,39}"
URL_OR_SLUG = r"(?:https://\s*github\.com/\s*w3c/\s*csswg-drafts/\s*issues/\s*|w3c/\s*csswg-drafts#)"
ISSUE = re.compile(r"<github-bot> OK, I'll post this discussion to " + URL_OR_SLUG
                   + r"(?P<id>[1-9][0-9]{0,7})(?=\s|\.|$)(?:\s*\.)?", re.I)
BOUNDARY = re.compile(r"github-bot[,:]\s+(?:end topic\b|take up\b|subtopic\b)", re.I)
RETURN = re.compile(
    rf"(?<![\w<]){SPEAKER}: (?P<action>we're over time, take it back to the issue"
    r"|we'll (?:go back to the issue|take (?:it|this|that) back to (?:the )?issue)"
    r"|(?:so )?let's take (?:it|this|that) back to (?:the )?issue)"
    r"(?=\s*(?:[.,!?…]|then\b)|\s+github-bot[,:]|\s*$)", re.I,
)
PROCEDURE_SWITCH = re.compile(
    r"\b(?:revok\w*|rescind\w*|retract\w*|supersed\w*|reopen\w*|"
    r"cancel\w*|withdraw\w*|withdr[ae]w\w*|revers\w*|instead|"
    r"do not (?:publish|return|take)|don't (?:publish|return|take)|"
    r"not (?:yet approved|(?:to )?send (?:it|this|that) back)|never approved)\b", re.I,
)
ISSUE_CLAIM = re.compile(
    r"(?:(?:The )?discussion|(?P<remaining>(?:The )?remaining discussion)) of issue #(?P<id>[1-9][0-9]{0,7}) was sent back to the issue tracker\.",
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
    premise: str = ""

    def finding(self):
        if self.conflicts:
            return None
        return ("rule.css_workflow", self.claim, "Supported", self.reason, [self.source_id])


def ordered_mentions(text, wanted):
    words = document(text)
    return bool(wanted) and any(words[j:j+len(wanted)] == wanted
                                for j in range(len(words)-len(wanted)+1))


def agenda_anchor(raw):
    anchors = list(ISSUE.finditer(raw))
    if len(anchors) != 1 or not 4 <= anchors[0].start() <= 300:
        return None
    heading = " ".join(raw[:anchors[0].start()].split())
    if (not heading or re.search(r"[<>]|https?://|\b(?:RESOLUTION|PROPOSED):", heading, re.I)
            or QUOTED.search(heading) or re.match(rf"^{SPEAKER}:\s", heading)):
        return None
    return anchors[0], heading


def explicit_agenda(raw):
    """Only signatures that give us the topic, not an arbitrary paragraph split."""
    text = " ".join(raw.split())
    lead = LEADING_ISSUE.match(text)
    if lead and re.search(r"\bgithub:\s*" + URL_OR_SLUG + re.escape(lead[1]) + r"(?!\d)",
                          text[:280], re.I):
        return lead[1], ()
    parsed = agenda_anchor(text)
    if parsed:
        anchor, heading = parsed
        tag = TOPIC_TAG.match(heading)
        return anchor["id"], tuple(document(t) for t in re.findall(
            r"\[([^]]+)\]", tag[1] if tag else ""))
    return None


TRAILING_BOT = re.compile(
    r"\s*github-bot[,:]\s+(?:end topic|take up " + URL_OR_SLUG +
    r"(?P<next_issue>[1-9][0-9]{0,7})(?:\s+\(comment\))?)\s*$", re.I,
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


TURN = re.compile(rf"(?<![\w<]){SPEAKER}:\s+")
EXPLICIT_HANDOFF = re.compile(
    r"\b(?:let me (?:summarize|write up) (?:it|this|that) and go back to the issue"
    r"|need to take (?:it|this|that) back to the issue"
    r"|take (?:it|this|that) back to the issue and (?:write\s+out|write\s+up|compare)\b)",
    re.I,
)
UNCERTAIN_ACTION = re.compile(
    r"\b(?:if|maybe|might|should we|could we|we could|don.t|do not|did not|not going to|"
    r"not necessary to|whether to|one option|consider|said|last meeting|previous meeting|"
    r"only if|provided that)\b", re.I,
)
ADOPTED_RESOLUTION = re.compile(r"(?<!PROPOSED )(?<!DRAFT )\bRESOLUTION:", re.I)
UNRESOLVED_PART = re.compile(
    r"\b(?:not going to resolve today|not resolved today|remaining (?:questions?|options?|"
    r"discussion|proposals?)|further discussion)\b", re.I,
)


def handbacks(section):
    """Return verbatim, speaker-attributed commitments, not hypothetical mentions."""
    candidates = [(m.start(),m.end()) for m in RETURN.finditer(section)]
    turns = list(TURN.finditer(section))
    for m in EXPLICIT_HANDOFF.finditer(section):
        turn = next((t for t in reversed(turns) if t.end() <= m.start()), None)
        if not turn or m.start() - turn.end() > 320:
            continue
        prior = section[max(turn.end(),m.start()-90):m.start()]
        # Qualifiers in the operative clause matter; a previous complete
        # sentence about an undecided part does not negate the directive.
        clause = re.split(r"[.!?…]\s*",prior)[-1]
        if UNCERTAIN_ACTION.search(clause) or QUOTED.search(clause):
            continue
        candidates.append((turn.start(),m.end()))
    accepted = []
    for start, end in candidates:
        following = section[end:]
        if re.match(r"\s*\?",following) or re.match(
                r"\s*[,.;…]*\s*(?:then\s*,?\s*)?(?:only if|if|provided that)\b",following,re.I):
            continue
        if PROCEDURE_SWITCH.search(following):
            continue
        if not any(a <= start <= b and end <= b for a,b in accepted):
            accepted.append((start,end))
    return accepted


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
        parsed = agenda_anchor(raw)
        if parsed is None or start != 0:
            return None
        anchor, heading = parsed
        if exact_issue and anchor["id"] != exact_issue["id"]:
            return None
        if not exact_issue and not re.search(r"\bdefault font-size\b",heading,re.I):
            return None
        bounds = BOUNDARY.search(raw,anchor.end())
        trusted_end = imported_agenda(ledger,index)
        if bounds is None and trusted_end is None:
            return None
        boundary_start = bounds.start() if bounds else len(raw)
        boundary_end = bounds.end() if bounds else len(raw)
        if boundary_end > stop:
            return None
        section = raw[anchor.end():boundary_start]
        actions = handbacks(section)
        if len(actions) != 1:
            return None
        left,right = actions[0]
        if not bounds and len(section)-right > 650:
            return None
        formal = list(ADOPTED_RESOLUTION.finditer(section))
        partial = exact_issue and exact_issue["remaining"]
        if formal:
            # The whole issue was not left open. Only certify an explicitly
            # narrower remaining discussion and require textual evidence that
            # the other option(s) were still undecided at the handback.
            if (not partial or formal[-1].end() >= right or
                    not UNRESOLVED_PART.search(section[formal[-1].end():right])):
                return None
        elif partial:
            return None
        conflicts = conflicts_after(rows,index,boundary_start,item,issue=anchor["id"])
        # This is a pair of verbatim source spans. It does not replace the ledger
        # or the follow-up scan, and is used only when the normal NLI window exceeds its limit.
        note = section[left:right]
        if len(note)>470:
            return None
        proof = raw[:anchor.end()]+" "+note
        desc = "尚未决定的剩余讨论" if partial else "退回讨论"
        return ScopedCssEvidence(text,row["id"],
            f"原议题 #{anchor['id']} 与明确的{desc}指令相符。",conflicts,proof)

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
