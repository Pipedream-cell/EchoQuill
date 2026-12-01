"""Compare explicit values in a few closed English minute formats."""
import re
from fractions import Fraction

RATE = r"(?:\d+-\d+/[1-9]\d*|\d+/[1-9]\d*|\d+(?:\.\d+)?)"
MONTH = r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
DATE = rf"{MONTH} (?:0?[1-9]|[12]\d|3[01])"
RANGE = re.compile(
    rf"Consistent with the Committee's decision to (?:lower|raise|maintain) the target range "
    rf"for the federal funds rate (?:to|at) (?P<lower>{RATE}) to (?P<upper>{RATE}) percent,"
    rf" the Board of Governors of the Federal Reserve System voted unanimously to "
    rf"(?:lower|raise|maintain) the interest rate paid on reserve balances (?:to|at) "
    rf"(?P<reserves>{RATE}) percent, effective {DATE}, \d{{4}}\.", re.I)
SCHEDULE = re.compile(
    rf"(?:(?:<[\w-]+> \+1 )*[\w-]+: get your votes in )?RESOLUTION: Publish (?:the document at https?://[\w./%#?&= -]+? as [A-Z]+|[\w-]+) "
    rf"at the earliest possible opportunity, aiming for (?P<target>{DATE}), "
    rf"no later than (?P<latest>{DATE})\.", re.I)
VOTE = re.compile(r"Voting against this action: (?P<opposed>None|\d+)\.", re.I)
CHANGE = re.compile(r"\b(?:retract\w*|revok\w*|cancel\w*|supersed\w*|amend\w*|"
                    r"rescind\w*|withdraw\w*|instead|correction|corrected|postponed|rescheduled)\b", re.I)


def number(value):
    return sum(Fraction(part) for part in value.split("-"))


def date(value):
    month, day = value.lower().split()
    return month, int(day)


def requested(claim):
    match = re.fullmatch(rf"The adopted range had an? (upper|lower) bound of ({RATE}) percent\.", claim, re.I)
    if match:
        return RANGE, match[1].lower(), number(match[2]), number
    match = re.fullmatch(rf"The reserve balance rate was set at ({RATE}) percent\.", claim, re.I)
    if match:
        return RANGE, "reserves", number(match[1]), number
    match = re.fullmatch(rf"({DATE}) was the (intended publication date|latest date in the publication resolution)\.", claim, re.I)
    if match:
        field = "target" if match[2].lower().startswith("intended") else "latest"
        return SCHEDULE, field, date(match[1]), date
    match = re.fullmatch(r"(Nobody|No one|\d+ members?) voted against this action\.", claim, re.I)
    if match:
        return VOTE, "opposed", int(match[1].split()[0]) if match[1][0].isdigit() else 0, vote_count
    return None


def vote_count(value):
    return 0 if value.lower() == "none" else int(value)


def compare(item, rows, segments):
    if item.get("kind") not in {"decision", "context", "finding"} or any(
            item.get(k) for k in ("owner", "due", "scope", "value", "track_id", "progress", "replaces")):
        return None
    spec = requested(item["text"])
    if spec is None:
        return None
    pattern, field, wanted, convert = spec
    matches = [(key, text, m) for key, text in rows if (m := pattern.fullmatch(text))]
    if not matches:
        return None
    key, text, match = matches[0]
    # An unqualified claim must identify one record. Leave edits, later uncited
    # discussion and repeated records for review rather than choosing a value.
    if pattern == VOTE and sum(s.lower().count("voting against this action:") for _, s in rows) != 1:
        return "Ambiguous", "Multiple vote records", key
    ids = {k for k, _ in rows}
    later = False
    followups = []
    for row in segments:
        if later:
            followups.append(row["raw"])
        later |= row["id"] == key
        if later and (row["id"] not in ids or CHANGE.search(row["raw"])):
            return "Ambiguous", "Later or revised evidence needs review", key
    source_row = next(row["raw"] for row in segments if row["id"] == key)
    before, _, after = source_row.partition(text)
    if re.search(r"\b(?:hypothetical|fictional|draft example|example only|proposed wording)\b", before, re.I):
        return "Ambiguous", "Passage may describe an example or proposed wording", key
    updates = {
        VOTE: r"\b(?:dissent|abstain|votes? against|voted against|opposed|opposing vote)",
        RANGE: r"\b(?:target range|reserve balances|reserve balance rate)",
        SCHEDULE: r"\b(?:target date|publication date|deadline|no later than|aiming for)",
    }
    if re.search(updates[pattern], " ".join([after, *followups]), re.I) or len(matches) != 1:
        return "Ambiguous", "Multiple or later statements about the same field", key
    status = "Supported" if convert(match[field]) == wanted else "Contradicted"
    return status, f"Matched {field} = {match[field]} | {text}", key
