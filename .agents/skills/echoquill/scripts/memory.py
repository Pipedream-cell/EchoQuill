"""Store verified meeting facts in a project SQLite database and query their evidence."""
import argparse
import hashlib
import json
import re
import sqlite3
from contextlib import closing
from datetime import date, datetime
from pathlib import Path

from decisions import EVENTS, TRANSITIONS
from render import render
from verify import verify
from review_policy import disposition

TASK_STATES = {"in_progress": "IN_PROGRESS", "completed": "COMPLETED", "cancelled": "CANCELLED"}
FINAL_TASK = {"COMPLETED", "CANCELLED"}


def identifier(value, limit=256):
    if not isinstance(value, str) or len(value) > limit or not re.fullmatch(r"[\w./-]+", value):
        raise ValueError(f"无效追踪编号 {value!r}")
    return value


def collect(meeting, ledger, draft):
    if draft["mode"] != "meeting":
        raise ValueError("跨会议历史需要会议草稿")
    render(ledger, draft)  # Apply citation, correction and within-meeting timeline checks first.
    sources = {r["id"]: (n, r) for n, r in enumerate(ledger["segments"])}
    events = []
    for n, item in enumerate(draft["items"], 1):
        kind = item["kind"]
        progress = item.get("progress")
        if kind == "context" and progress:
            if not item.get("track_id"):
                raise ValueError("后续进度需要已有的 track_id")
            if progress in TASK_STATES:
                category, state = "task", TASK_STATES[progress]
            elif progress == "revoked":
                category, state = "decision", "REVOKED"
            else:
                raise ValueError(f"未知进度 {progress}")
        elif kind in {"action", "decision", "decision_event"} and progress is None:
            category = "task" if kind == "action" else "decision"
            state = {"action":"ASSIGNED", "decision":"APPROVED"}.get(kind)
            if kind == "decision_event":
                state = EVENTS[item["event"]][0]
        elif any(k in item for k in ("progress", "track_id", "replaces")):
            raise ValueError("此条目的类别与追踪字段不兼容")
        else:
            continue
        checked, findings = verify(ledger, draft, item)
        outcome = disposition(item, checked, findings)
        if checked is None and any(f[0] == "item" for f in findings):
            raise ValueError(f"第 {n} 条追踪事实尚未通过复核，本次会议未入库")
        stored = checked if checked is not None else item
        if "track_id" in item:
            key = identifier(item["track_id"])
        elif kind == "decision_event":
            key = f'{meeting}/{item["decision_id"]}'
        else:
            identity = [kind, stored["text"], stored.get("owner"), item["evidence"]]
            digest = hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()[:16]
            key = f"{meeting}/{kind}-{digest}"
        replaces = item.get("replaces")
        if replaces is not None:
            identifier(replaces)
            if state != "APPROVED" or key == replaces:
                raise ValueError("只有新批准的另一决策可以取代已有决策")
        proof = []
        for ref in item["evidence"]:
            pos, r = sources[ref["id"].strip()]
            proof.append(dict(segment=r["id"], quote=ref["quote"].strip(), start=r["start"], end=r["end"]))
        pos, anchor = sources[proof[0]["segment"]]
        order = (anchor["start"] if anchor["start"] is not None else pos, pos,
                 anchor["raw"].index(proof[0]["quote"]), n)
        events.append((order, dict(key=key, category=category, state=state, text=stored["text"],
                                   owner=stored.get("owner"), due=stored.get("due"), replaces=replaces,
                                   evidence=proof, review_state=outcome,
                                   review_findings=findings)))
    return [event for _, event in sorted(events, key=lambda pair: pair[0])]


def records(db, cutoff=None):
    sql = """SELECT m.id AS meeting, m.held, m.source, m.title, e.fact
             FROM meetings m JOIN events e ON m.id=e.meeting"""
    params = ()
    if cutoff:
        sql += " WHERE substr(held,1,10)<=?"
        params = (cutoff,)
    for meeting, held, source, title, fact in db.execute(sql+" ORDER BY held, m.id, e.seq", params):
        yield dict(meeting=meeting, held=held, source=source, title=title, **json.loads(fact))


def replay(db, cutoff=None):
    tracks = {}
    changes = []
    for event in records(db, cutoff):
        if event.get("review_state") not in (None, "VERIFIED", "CORRECTABLE"):
            continue
        key, category, state = event["key"], event["category"], event["state"]
        history = tracks.setdefault(key, [])
        prior = history[-1] if history else None
        old = prior["state"] if prior else None
        if prior and prior["meeting"] != event["meeting"] and prior["held"] == event["held"]:
            raise ValueError(f"{key} 的两次会议时间相同，请补充实际先后时间")
        if prior and prior["category"] != category:
            raise ValueError(f"{key} 同时被用于任务和决策")
        if category == "task":
            valid = (old is None and state == "ASSIGNED") or (
                old in {"ASSIGNED", "IN_PROGRESS"} and state in TASK_STATES.values())
        else:
            valid = state in TRANSITIONS.get(old, set())
        if not valid:
            raise ValueError(f"{key} 缺少先前记录或状态顺序错误：{old} → {state}")
        history.append(event)
        if event["replaces"]:
            target = event["replaces"]
            replaced = tracks.get(target, [])
            if not replaced or replaced[-1]["category"] != "decision" or replaced[-1]["state"] != "APPROVED":
                raise ValueError(f"找不到仍然生效的旧决策 {target}")
            before = replaced[-1]
            if before["meeting"] != event["meeting"] and before["held"] == event["held"]:
                raise ValueError("取代关系需要明确的会议先后时间")
            after = dict(event, key=target, state="SUPERSEDED", successor=key)
            replaced.append(after)
            changes.append(dict(before=before, after=after))
        if state in {"REVOKED", "SUPERSEDED"}:
            changes.append(dict(before=prior, after=event))
    return tracks, changes


def ingest(db, meeting, held, ledger, draft, replace=False):
    identifier(meeting, limit=128)
    stamp = datetime.fromisoformat(held)
    if stamp.tzinfo is not None:
        raise ValueError("请使用项目当地会议时间，不带时区")
    held = stamp.isoformat()
    facts = [json.dumps(f, ensure_ascii=False, sort_keys=True) for f in collect(meeting, ledger, draft)]
    details = (held, ledger["source"], draft["title"])
    db.execute("PRAGMA foreign_keys=ON")
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS meetings(
                   id TEXT PRIMARY KEY, held TEXT NOT NULL, source TEXT NOT NULL, title TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS events(
                   meeting TEXT REFERENCES meetings(id) ON DELETE CASCADE, seq INTEGER, fact TEXT NOT NULL,
                   PRIMARY KEY(meeting,seq))""")
        previous = db.execute("SELECT held, source, title FROM meetings WHERE id=?", (meeting,)).fetchone()
        if previous:
            existing = [r[0] for r in db.execute("SELECT fact FROM events WHERE meeting=? ORDER BY seq", (meeting,))]
            if previous == details and existing == facts:
                return "already_imported"
            # Upgrade audit metadata when re-importing the same legacy facts.
            legacy = [json.loads(raw) for raw in existing]
            fresh = [json.loads(raw) for raw in facts]
            upgrade = (previous == details and all("review_state" not in f for f in legacy)
                       and legacy == [{k:v for k,v in f.items()
                                       if k not in ("review_state","review_findings")} for f in fresh])
            if not replace and not upgrade:
                raise ValueError("同一会议已存在不同记录；核对后可用 --replace 替换")
            db.execute("DELETE FROM meetings WHERE id=?", (meeting,))
        db.execute("INSERT INTO meetings VALUES(?,?,?,?)", (meeting, *details))
        db.executemany("INSERT INTO events VALUES(?,?,?)", ((meeting,i,f) for i,f in enumerate(facts)))
        replay(db)  # A replacement may invalidate later meetings. Roll back the whole import.
    return "imported"


def query(db, kind, since=None, until=None, as_of=None, owner=None, unresolved=False):
    if kind == "disputes":
        return [e for e in records(db, as_of) if e.get("review_state") not in (None, "VERIFIED", "CORRECTABLE")
                and (not since or since <= e["held"][:10]) and (not until or e["held"][:10] <= until)]
    tracks, changes = replay(db, as_of)
    def in_range(event):
        day = event["held"][:10]
        return (not since or since<=day) and (not until or day<=until)
    if kind == "changes":
        return [change for change in changes if in_range(change["after"])]
    result = []
    for history in tracks.values():
        first, last = history[0], history[-1]
        if kind == "tasks":
            if first["category"] != "task" or not in_range(first):
                continue
            if (owner and first["owner"] != owner) or (unresolved and last["state"] in FINAL_TASK):
                continue
        elif first["category"] != "decision" or not in_range(last):
            continue
        state = "UNKNOWN" if last["state"] == "ASSIGNED" else last["state"]
        result.append(dict(id=first["key"], status=state, owner=first["owner"], due=first["due"],
                           original=first["text"], history=history))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("ingest")
    add.add_argument("source", type=Path)
    add.add_argument("draft", type=Path)
    add.add_argument("--meeting", required=True)
    add.add_argument("--at", required=True)
    add.add_argument("--replace", action="store_true")
    for name in ("tasks", "decisions", "changes", "disputes"):
        cmd = commands.add_parser(name)
        for flag in ("--since", "--until", "--as-of"):
            cmd.add_argument(flag, type=lambda s: date.fromisoformat(s).isoformat())
        if name == "tasks":
            cmd.add_argument("--owner")
            cmd.add_argument("--unresolved", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "ingest":
            ledger, draft = (json.loads(p.read_text(encoding="utf-8-sig")) for p in (args.source,args.draft))
            with closing(sqlite3.connect(args.database)) as db:
                answer = ingest(db,args.meeting,args.at,ledger,draft,args.replace)
        else:
            if args.since and args.until and args.since > args.until:
                raise ValueError("查询起始日期晚于结束日期")
            with closing(sqlite3.connect(args.database.resolve().as_uri()+"?mode=ro",uri=True)) as db:
                answer = query(db,args.command,args.since,args.until,args.as_of,
                               getattr(args,"owner",None),getattr(args,"unresolved",False))
        print(json.dumps(answer,ensure_ascii=False,indent=2))
    except (KeyError, TypeError, ValueError, OSError, sqlite3.Error) as exc:
        parser.exit(1,f"项目记忆操作失败：{exc}\n")


if __name__ == "__main__":
    main()
