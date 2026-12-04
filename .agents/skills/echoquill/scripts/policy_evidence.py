"""Narrow typed evidence from FOMC-style policy minutes, not general numeric inference."""
from decimal import Decimal
import re

NUMBER = r"[0-9]{1,2}(?:\.[0-9]{1,4})?"
BOUND = rf"(?:[0-9]{{1,2}}-[13]/[24]|{NUMBER})"
LAST = r"[A-Z][a-z]+(?:[-'][A-Z][a-z]+)?"
PERSON = rf"{LAST}(?: [A-Z]\.)* {LAST}"
NAMES = rf"{PERSON}(?:(?:, (?:and )?| and ){PERSON})*"
BOARD_HEADER = "Consistent with the Committee's decision to "
ADOPTION = re.compile(
    re.escape(BOARD_HEADER)
    + rf"(?:leave the target range for the federal funds rate (?P<hold>unchanged)|"
      rf"(?P<direction>lower|raise|maintain) the target range for the federal funds rate "
      rf"(?:to|at) (?P<low>{BOUND}) to (?P<high>{BOUND}) percent), "
      rf"the Board of Governors of the Federal Reserve System voted unanimously to "
      rf"(?P<move>lower|raise|maintain) the interest rate paid on reserve balances "
      rf"(?:to|at) (?P<rate>{NUMBER}) percent, effective [A-Z][a-z]+ [0-9]{{1,2}}, [0-9]{{4}}\."
)
VOTE_HEADER = "Voting against this action:"
VOTE = re.compile(rf"{VOTE_HEADER} (?P<against>None|{NAMES})\.(?=\s|$)")
WANT_CUT = re.compile(
    rf"(?:Governor|President) (?P<name>{LAST}) preferred at this meeting to lower the target range "
    rf"for the federal funds rate by (?P<points>[0-9]{{1,3}}) basis points to "
    rf"{BOUND} to {BOUND} percent(?=\s|[.,])"
)
WANT_HOLD = re.compile(
    rf"(?:Governor|President) (?P<name>{LAST}) (?:dissented because (?:he|she|they) preferred to "
    rf"maintain the target range for the federal funds rate at {BOUND} to {BOUND} percent"
    r"|preferred no change in the federal funds target range)(?=\s|[.,])"
)
CUTOFF = re.compile(
    r"\b(?:recount\w*|rescinded|revoked|revised|superseded|withdrawn|on reconsideration|"
    r"correct(?:ed|ion) (?:vote|rate|record|figures?))\b", re.I,
)
EMBEDDED = re.compile(r"\b(?:example|hypothetic\w*|quoted|draft|simulat\w*)\b",re.I)
C_RATE = re.compile(rf"The reserve balance rate (?P<move>was set at|stayed at|was maintained at|"
                    rf"was raised to|was lowered to) (?P<number>{NUMBER}) percent\.")
C_CEILING = re.compile(rf"The adopted range had an upper bound of (?P<number>{NUMBER}) percent\.")
C_NAMED_VOTE = re.compile(rf"(?P<name>{LAST}) voted against this action\.")
C_CUT = re.compile(rf"(?P<name>{LAST}) favored a (?P<points>quarter-point|half-point|[0-9]{{1,3}}-basis-point) cut\.")
C_HOLD = re.compile(rf"(?P<name>{LAST}) wanted to hold the target range steady\.")
MOVE = {"stayed at": "maintain", "was maintained at": "maintain",
        "was raised to": "raise", "was lowered to": "lower"}


def bound(value):
    if "-" not in value:
        return Decimal(value)
    whole, fraction = value.split("-")
    top, bottom = fraction.split("/")
    return Decimal(whole) + Decimal(top) / Decimal(bottom)


def formal_start(raw, start):
    prefix = raw[:start]
    if not prefix.strip():
        return True
    if raw[:start].count("```") % 2 or raw[:start].count("~~~") % 2:
        return False
    if not prefix.rsplit("\n", 1)[-1].strip() and "\n" in prefix:
        last = prefix.rstrip().splitlines()[-1]
        return not (last.rstrip().endswith(":") or EMBEDDED.search(last))
    end = prefix.rstrip()
    return end[-1:] in ".!?" and not EMBEDDED.search(end[-80:])


def monetary_policy_finding(ledger, item):
    if (item.get("kind") != "context" or len(item.get("evidence", [])) != 1
            or any(k in item for k in ("owner", "due", "track_id", "progress", "replaces"))):
        return None
    rows = ledger["segments"]
    if any(r.get("second_pass", {}).get("status") == "disagree" for r in rows):
        return None
    proof = item["evidence"][0]
    quote = proof.get("quote", "")
    cited = [r for r in rows if r["id"] == proof.get("id")]
    if not quote or len(cited) != 1 or cited[0]["raw"].count(quote) != 1:
        return None
    ref = cited[0]
    raw = ref["raw"]
    start = raw.index(quote)
    stop = start + len(quote)
    # Do not join votes or decisions across meetings, or accept a partial template.
    if sum(r["raw"].count(BOARD_HEADER) for r in rows) != 1:
        return None
    blocks = [(i, m) for i,r in enumerate(rows) for m in ADOPTION.finditer(r["raw"])
              if formal_start(r["raw"],m.start())]
    if len(blocks) != 1:
        return None
    board_index, adopted = blocks[0]
    if adopted["high"] and bound(adopted["low"]) > bound(adopted["high"]):
        return None
    if min(Decimal(adopted["rate"]), Decimal(100) - Decimal(adopted["rate"])) < 0:
        return None

    def follows(index, m):
        rest = " ".join([rows[index]["raw"][m.end():], *(r["raw"] for r in rows[index+1:])])
        return CUTOFF.search(rest)

    def attributable(i,m):
        return (rows[i]["id"] == ref["id"] and start <= m.start() < m.end() <= stop
                and not follows(i,m))

    def finding(ok, kind):
        return ("rule.monetary_policy", item["text"], "Supported" if ok else "Contradicted",
                kind, [ref["id"]])

    text = item["text"]
    rate = C_RATE.fullmatch(text)
    ceiling = C_CEILING.fullmatch(text)
    board_move = re.fullmatch(r"The Board voted to (raise|lower|maintain) the rate paid on reserves\.", text)
    if text == "The target range was left unchanged." or rate or ceiling or board_move:
        if not attributable(board_index, adopted):
            return None
        if rate:
            direction = MOVE.get(rate["move"])
            good = Decimal(rate["number"]) == Decimal(adopted["rate"]) and (direction is None or direction == adopted["move"])
            return finding(good, "按正式表决的准备金利率及调整方向核对，未使用贴现率。")
        if ceiling:
            return (finding(Decimal(ceiling["number"]) == bound(adopted["high"]),
                            "与正式通过的目标区间上限核对，未采用个人所提区间。")
                    if adopted["high"] else None)
        if board_move:
            return finding(board_move[1] == adopted["move"], "与理事会对准备金利率的正式表决方向核对。")
        return finding(bool(adopted["hold"] or adopted["direction"] == "maintain"),
                       "与委员会通过的目标区间调整方向核对。")

    no = text == "Nobody voted against this action."
    named = C_NAMED_VOTE.fullmatch(text)
    if no or named:
        if sum(r["raw"].count(VOTE_HEADER) for r in rows) != 1:
            return None
        votes = [(i,m) for i,r in enumerate(rows) for m in VOTE.finditer(r["raw"])
                 if formal_start(r["raw"],m.start())]
        if len(votes) != 1:
            return None
        i,m = votes[0]
        if i > board_index or (i == board_index and m.start() >= adopted.start()) or not attributable(i,m):
            return None
        dissent = [] if m["against"] == "None" else [
            v.group().split()[-1] for v in re.finditer(PERSON, m["against"])]
        if len(set(dissent)) != len(dissent):
            return None
        return finding(not dissent if no else named["name"] in dissent,
                       "与明确的反对票记录核对；未把缺少记录当成无人反对。")

    cut, hold = C_CUT.fullmatch(text), C_HOLD.fullmatch(text)
    if cut or hold:
        claim = cut or hold
        evidence = [(i,m) for i,r in enumerate(rows) for pattern in (WANT_CUT, WANT_HOLD)
                    for m in pattern.finditer(r["raw"])
                    if m["name"] == claim["name"] and formal_start(r["raw"],m.start())]
        if len(evidence) != 1 or not attributable(*evidence[0]):
            return None
        i,m = evidence[0]
        following = raw[m.end():]
        if re.match(r"\s*(?:only if|subject to|provided that)\b", following, re.I):
            return None
        observed = m.groupdict().get("points")
        if hold:
            return finding(observed is None, "与所指人物的明确个人主张核对，未代替表决结果。")
        word = cut["points"]
        desired = 25 if word == "quarter-point" else 50 if word == "half-point" else int(word.split("-")[0])
        return finding(observed is not None and int(observed) == desired,
                       "与所指人物的主张方向及基点换算核对，未代替表决结果。")
    return None
