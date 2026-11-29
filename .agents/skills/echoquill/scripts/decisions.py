"""Replay reviewed meeting events in source order and derive the current state."""
import re

# Event names distinguish amendments from competing views within DISCUSSING.
EVENTS = {
    "propose": ("PROPOSED", "初始提议"),
    "discuss": ("DISCUSSING", "讨论"),
    "revise": ("DISCUSSING", "方案修订"),
    "dispute": ("DISCUSSING", "产生分歧"),
    "approve": ("APPROVED", "已批准"),
    "reject": ("REJECTED", "已否决"),
    "defer": ("DEFERRED", "已延期"),
    "revoke": ("REVOKED", "已撤回"),
    "supersede": ("SUPERSEDED", "已被取代"),
}
TRANSITIONS = {
    None: {"PROPOSED", "DISCUSSING", "APPROVED", "DEFERRED", "REJECTED"},
    "PROPOSED": {"DISCUSSING", "APPROVED", "DEFERRED", "REJECTED", "REVOKED", "SUPERSEDED"},
    "DISCUSSING": {"DISCUSSING", "APPROVED", "DEFERRED", "REJECTED", "REVOKED", "SUPERSEDED"},
    "DEFERRED": {"DISCUSSING", "APPROVED", "REJECTED", "REVOKED", "SUPERSEDED"},
    "APPROVED": {"REVOKED", "SUPERSEDED"},
}


def timelines(events, segments):
    positions = {key: i for i, key in enumerate(segments)}
    timed = all(row["start"] is not None for row in segments.values())
    grouped = {}
    for item, verified in events:
        topic = item["decision_id"]
        if not isinstance(topic, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", topic):
            raise ValueError("决策编号须为字母开头的短编号，例如 D1")
        if item["event"] not in EVENTS:
            raise ValueError(f"{topic} 使用了未知决策事件")
        # The first citation locates the event. Later citations supply context.
        anchor = item["evidence"][0]
        key, quote = anchor["id"].strip(), anchor["quote"].strip()
        row = segments[key]
        if row["raw"].count(quote) != 1:
            raise ValueError(f"{key} 的决策引文位置不唯一，请延长引文")
        position = (row["start"] if timed else positions[key], positions[key], row["raw"].index(quote))
        grouped.setdefault(topic, []).append((position, item, verified))

    for topic, entries in grouped.items():
        entries.sort(key=lambda entry: entry[0])
        previous = None
        complete = all(verified for _, _, verified in entries)
        last_position = None
        for position, item, _ in entries:
            if position == last_position:
                raise ValueError(f"{topic} 有多个事件使用同一原文位置")
            last_position = position
            current = EVENTS[item["event"]][0]
            if complete and current not in TRANSITIONS.get(previous, set()):
                raise ValueError(f"{topic} 的决策状态不能从 {previous} 进入 {current}")
            previous = current
        yield topic, [item for _, item, _ in entries], complete
