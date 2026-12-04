"""Verify a cited publication resolution without ignoring later minutes."""
from datetime import date
import re

MONTHS = {month.lower(): i for i, month in enumerate((
    "", "January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December",
)) if month}
DAY = r"(?:[0-9]{4}-[0-9]{2}-[0-9]{2}|[A-Za-z]+ [0-9]{1,2})"
SLUG = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"
DATES = rf"aiming for (?P<target>{DAY}), no later than (?P<limit>{DAY})"
COMPACT = re.compile(rf"RESOLUTION: Publish (?P<doc>{SLUG}), {DATES}\.")
FPWD = re.compile(
    rf"RESOLUTION: Publish the document at https://[A-Za-z0-9./_ -]+"
    rf" as FPWD at the earliest possible opportunity, {DATES}\."
    rf' The short name will be "(?P<doc>{SLUG})"\.'
)
CLAIMS = (
    ("target", re.compile(rf"(?P<day>{DAY}) was the intended publication date\.")),
    ("limit", re.compile(rf"(?P<day>{DAY}) was the latest date in the publication resolution\.")),
    ("limit", re.compile(rf"The group set (?P<day>{DAY}) as the absolute latest publication date\.")),
    ("target", re.compile(rf"The intended publication date for (?P<doc>{SLUG}) was (?P<day>{DAY})\.")),
    ("limit", re.compile(rf"The latest permitted publication date for (?P<doc>{SLUG}) was (?P<day>{DAY})\.")),
)


def parse_day(value):
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        dt = date.fromisoformat(value)
        return dt.year, dt.month, dt.day
    name, day = value.split()
    dt = date(2001, MONTHS[name.lower()], int(day))
    return None, dt.month, dt.day


SPEAKER = r"[A-Za-z][A-Za-z0-9_-]{0,40}"
ACK = re.compile(rf"{SPEAKER}: (?:OK\. )?RESOLVED\.", re.I)
NEXT_TOPIC = re.compile(r"(?:…\s*)?(?:Next (?:item|topic):|#{1,6}\s+Topic:)", re.I)
CHANGE = re.compile(
    r"\b(?:cancel\w*|revok\w*|retract\w*|withdraw\w*|withdr[ae]w\w*|"
    r"reschedul\w*|postpon\w*|supersed\w*|delay\w*|amend\w*|deferr?\w*|"
    r"reconsider\w*|instead|push(?:ed)? (?:it|the\s+\w+) (?:back|out)|"
    r"bring (?:it|the\s+\w+) forward|won.t be ready|"
    r"chang\w*\s+(?:it|the (?:date|deadline|target|schedule|plan))|"
    r"mov\w*\s+(?:it|the (?:date|deadline|target|schedule|plan)))\b"
    r"|撤回|取消|推迟|提前|延期|改期|取代",
    re.I,
)
LATER_DATE = re.compile(
    r"\b(?:[0-9]{4}-[0-9]{2}-[0-9]{2}|"
    r"(?:January|February|March|April|May|June|July|August|September|October|November|December"
    r"|Jan|Feb|Mar|Apr|Aug|Sep|Sept|Oct|Nov|Dec)\.?\s+[0-9]{1,2}"
    r"|(?:next|this)\s+(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)"
    r"|by then|(?:a|one|two|three|four|[0-9]+)\s+(?:days?|weeks?|months?)\s+later)\b", re.I,
)


def is_adoption(raw, match):
    """Accept a standalone record or a narrowly corroborated flattened minute."""
    prefix = raw[:match.start()]
    if not prefix.strip():
        return True
    if re.search(r"```|~~~|[“”]", prefix):
        return False
    previous_line = prefix.splitlines()[-1] if prefix.splitlines() else ""
    if ("\n" in prefix and not prefix.rsplit("\n", 1)[1].strip()
            and re.fullmatch(rf"(?:#{{1,6}} )?Topic: {re.escape(match['doc'])}",
                             previous_line.strip(), re.I)):
        return True
    # Some official HTML fixtures flatten scribe lines. Require the actual
    # proposal text, votes by distinct people and the immediate ratification.
    before = " ".join(prefix.split())
    statement = match[0].removeprefix("RESOLUTION: ")
    text = " ".join(statement.split())
    vote_section = re.search(r"Proposed: " + re.escape(text) + rf" (?P<votes>(?:<{SPEAKER}> \+1 ){{2,}})"
                             rf"{SPEAKER}: get your votes in$", before, re.I)
    if vote_section is None:
        return False
    votes = set(re.findall(rf"<({SPEAKER})>", vote_section["votes"]))
    return len(votes) >= 2 and ACK.match(" ".join(raw[match.end():].split())) is not None


def no_unresolved_followup(rows, index, match):
    doc = match["doc"]
    tail = " ".join(" ".join([rows[index]["raw"][match.end():]] +
                             [r["raw"] for r in rows[index + 1:]]).split())
    if not tail:
        return True
    ack = ACK.match(tail)
    tail = tail[ack.end():].strip() if ack else tail
    if not tail:
        return True
    # Don't silently discard unknown discussion that is still in this topic.
    boundary = NEXT_TOPIC.match(tail)
    if boundary is None:
        return False
    rest = tail[boundary.end():]
    named_again = re.search(r"(?<![a-z0-9-])" + re.escape(doc) + r"(?![a-z0-9-])",
                            rest, re.I)
    # A topic transition alone isn't proof the item never came back. Search
    # through the remaining minutes, including uncited segments.
    return not (named_again or CHANGE.search(rest) or LATER_DATE.search(rest)
                or COMPACT.search(rest) or FPWD.search(rest))


def publication_date_finding(ledger, item):
    if (item.get("kind") != "context" or len(item.get("evidence", [])) != 1
            or any(k in item for k in ("owner", "due", "track_id", "progress", "replaces"))):
        return None
    rows = ledger["segments"]
    proof = item["evidence"][0]
    if any(r.get("second_pass", {}).get("status") == "disagree" for r in rows):
        return None
    matches = []
    for index, row in enumerate(rows):
        raw = row["raw"]
        if row["id"] != proof.get("id"):
            continue
        quote = proof.get("quote", "")
        if not quote or raw.count(quote) != 1:
            return None
        start = raw.index(quote)
        for pattern in (COMPACT, FPWD):
            matches.extend((index, m) for m in pattern.finditer(raw) if
                           start <= m.start() < m.end() <= start + len(quote))
    if len(matches) != 1:
        return None
    index, resolution = matches[0]
    row = rows[index]
    if not is_adoption(row["raw"], resolution) or not no_unresolved_followup(rows, index, resolution):
        return None
    claim = item["text"]
    for role, pattern in CLAIMS:
        match = pattern.fullmatch(claim)
        if not match:
            continue
        if match.groupdict().get("doc", resolution["doc"]) != resolution["doc"]:
            return None
        try:
            start, end, candidate = (parse_day(value) for value in
                                     (resolution["target"], resolution["limit"], match["day"]))
        except (ValueError, KeyError):
            return None
        if len({x[0] is None for x in (start, end, candidate)}) != 1:
            return None
        offset = int(start[0] is None)
        if start[offset:] > end[offset:]:
            return None
        expected = start if role == "target" else end
        status = "Supported" if candidate == expected else "Contradicted"
        role_name = "目标日期" if role == "target" else "最晚日期"
        reason = f'完整发布决议明确列出的{role_name}为 {resolution[role]}。'
        return ("rule.publication_date", claim, status, reason, [row["id"]])
    return None
