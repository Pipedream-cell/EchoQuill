"""Evidence for date roles in a single explicit publication resolution."""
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


def publication_date_finding(ledger, item):
    # The proof must be the whole ledger, not a quote chosen from a meeting with
    # possible subsequent amendments, ASR differences, or unrelated decisions.
    if (item.get("kind") != "context" or len(ledger["segments"]) != 1
            or len(item.get("evidence", [])) != 1
            or any(k in item for k in ("owner", "due", "track_id", "progress", "replaces"))):
        return None
    row = ledger["segments"][0]
    proof = item["evidence"][0]
    if (proof.get("id") != row["id"] or proof.get("quote") != row["raw"]
            or row.get("second_pass", {}).get("status") == "disagree"):
        return None
    raw = " ".join(row["raw"].split())
    resolution = COMPACT.fullmatch(raw) or FPWD.fullmatch(raw)
    if resolution is None:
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
