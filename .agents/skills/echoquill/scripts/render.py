"""Validate an agent's editorial draft and publish a linked pair of Markdown files."""
import argparse
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote as urlquote

from decisions import EVENTS, timelines
from verify import verify
from review_policy import alert_key, disposition

MODES = {
    "meeting": ("会议纪要", {"decision": "已定事项", "context": "讨论要点", "action": "行动项", "open": "待定事项"}),
    "study": ("课堂笔记", {"concept": "核心概念", "example": "例子与边界", "practice": "练习与复习", "open": "待弄清的问题"}),
    "brief": ("汇报简报", {"finding": "主要结论", "metric": "指标报表", "risk": "风险与限制", "next": "下一步"}),
}
AUDIT = "核对记录.md"


def required(data, key):
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"缺少非空文本字段 {key}")
    return value.strip()


def cell(value):
    return " ".join(value.splitlines()).replace("|", r"\|")


def timecode(value):
    ms = round(value * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}.{ms % 1000:03d}"


def locate(row):
    return row["id"] if row.get("start") is None else f'{timecode(row["start"])}–{timecode(row["end"])}'


def citation(row, names=None):
    label = row["id"]
    if row["start"] is not None:
        stamp = timecode(row["start"]).split(".")[0]
        label = stamp[3:] if stamp.startswith("00:") else stamp
    attribution = row.get("attribution", {})
    if attribution.get("status") == "single":
        speaker = attribution["speakers"][0]
        label += " · " + (names or {}).get(speaker, speaker)
    return f'[{label}]({AUDIT}#{row["id"]})'


def check_proof(proof, sources):
    key, quote = required(proof, "id"), required(proof, "quote")
    if key not in sources or quote not in sources[key]["raw"]:
        raise ValueError(f"引文未在 {key} 原文中找到：{quote}")
    return key, quote


def corrections(draft, segments, all_sources):
    by_id = {key: [] for key in segments}
    for c in draft.get("corrections", []):
        key, before, why = required(c, "id"), required(c, "before"), required(c, "reason")
        if key not in segments or before not in segments[key]["raw"]:
            raise ValueError(f"{key} 没有待勘误原词 {before}")
        status = c["status"]
        if status not in ("fix", "review"):
            raise ValueError("勘误状态应为 fix 或 review")
        after = c.get("after", "")
        support = ""
        if status == "fix":
            after = required(c, "after")
            proof_id, quote = check_proof(c["proof"], all_sources)
            if after == before or after not in quote:
                raise ValueError("已确认勘误需引用含正确写法的证据")
            support = f'（[{proof_id}](#{proof_id})，原文“{quote}”）'
        elif after:
            raise ValueError("未确认项请在 reason 解释疑点，after 留空")
        raw = segments[key]["raw"]
        if raw.count(before) != 1:
            raise ValueError(f"{key} 内有重复原词，请延长 before 到唯一短语")
        start = raw.index(before)
        stop = start + len(before)
        if any(start < b and a < stop for a, b, *_ in by_id[key]):
            raise ValueError(f"{key} 的勘误区间重叠")
        by_id[key].append((start, stop, before, after, why + support))
    return by_id


def render(ledger, draft, media_url=None):
    if ledger.get("version") != 1 or not ledger["segments"]:
        raise ValueError("转写底稿版本不匹配或为空")
    segments = {row["id"]: row for row in ledger["segments"]}
    refs = {r["id"]: r for r in ledger.get("references", [])}
    mode_name, kinds = MODES[draft["mode"]]
    edits = corrections(draft, segments, {**segments, **refs})
    title = required(draft, "title")
    body = [f"# {title}", "", f"{mode_name} · 来源：{ledger['source']}", ""]
    diarization = ledger.get("origin", {}).get("diarization")
    names = (diarization or {}).get("confirmed_names", {})
    items = draft["items"]
    if not isinstance(items, list) or not items:
        raise ValueError("需要至少一项有来源的内容")
    groups = {kind: [] for kind in kinds}
    checks = []
    events = []
    flagged = {}
    background = []
    unknown_owners = {}
    alerted_segments = set()
    withheld = 0
    corrected = False
    for number, item in enumerate(items, 1):
        kind, text = required(item, "kind"), required(item, "text")
        is_event = kind == "decision_event" and draft["mode"] == "meeting"
        if not is_event and kind not in groups:
            raise ValueError(f"{mode_name}没有栏目 {kind}")
        if not isinstance(item.get("evidence"), list) or not item["evidence"]:
            raise ValueError(f"缺少原文依据：{text}")
        keys = dict.fromkeys(check_proof(p, segments)[0] for p in item["evidence"])
        cites = "、".join(citation(segments[k], names) for k in keys)
        original = item
        original_text = text
        item, findings = verify(ledger, draft, item)
        state = disposition(original, item, findings)
        if state == "CRITICAL":
            issue = alert_key(original, findings)
            alerted_segments.update(i for field, _, _, _, ids in findings if field == "asr.readings" for i in ids)
            problem = next((why for field, _, _, why, _ in findings if field == "asr.readings"), None)
            label = "请回听并比较两种转写候选" if problem else "请核对关键事实与原文"
            flagged.setdefault(issue, [label, cites, []])[2].append(str(number))
        checks.extend([f'<a id="review-{number}"></a>', f"### 条目 {number} · {kind} · {state}", ""])
        for field, span, status, reason, ids in findings:
            links = "、".join(f"[{key}](#{key})" for key in ids)
            checks.append(f"- {status} · {field} · “{span}”　{reason} {links}")
        if item and item["text"] != original_text:
            corrected = True
            checks.append(f'- Supported · 校正后 · “{item["text"]}”')
        checks.append("")
        publish = state in {"VERIFIED", "CORRECTABLE"}
        if is_event:
            events.append((item if publish else original, publish))
            continue
        if not publish:
            if state == "AMBIGUOUS":
                background.append(f"- 条目 {number} · 原文存在多种解读。　{cites}")
            elif state == "UNSUPPORTED":
                withheld += 1
                if any(f == "owner" and status == "Insufficient" for f, _, status, _, _ in findings):
                    unknown_owners[cites] = f"- 此处未能确认负责人。　{cites}"
            continue
        text = item["text"]
        if kind == "action":
            line = f'| {cell(text)} | {cell(item.get("owner") or "未明确")} | {cell(item.get("due") or "未明确")} | {cites} |'
        elif kind == "metric":
            line = f'| {cell(text)} | {cell(required(item, "value"))} | {cell(item.get("scope") or "未说明")} | {cites} |'
        elif kind == "next":
            details = [f"{label}：{cell(item[field])}" for field, label in (("owner", "负责人"), ("due", "期限"))
                       if item.get(field)]
            suffix = "（" + "，".join(details) + "）" if details else ""
            line = f"- {text}{suffix}　{cites}"
        else:
            line = f"- {text}　{cites}"
        groups[kind].append(line)
    history = []
    if events:
        # Legacy decision rows have no topic ID and could repeat a revoked result.
        if any(item["kind"] == "decision" for item in items):
            raise ValueError("启用决策时间线后，请将已定事项统一写成 decision_event")
        body.extend(["## 决策现状", ""])
        for topic, ordered, complete in timelines(events, segments):
            anchor = "timeline-" + topic
            link = f"[时间线]({AUDIT}#{anchor})"
            history.extend([f'<a id="{anchor}"></a>', f"### {topic}", ""])
            for event in ordered:
                state, label = EVENTS[event["event"]]
                proof = event["evidence"][0]
                row = segments[proof["id"].strip()]
                location = f'[{locate(row)}](#{row["id"]})'
                history.append(f'- {location} · {label}（{state}） · 原话：“{proof["quote"]}”')
            history.append("")
            if complete:
                latest = ordered[-1]
                state, label = EVENTS[latest["event"]]
                cites = "、".join(citation(segments[k], names) for k in dict.fromkeys(p["id"].strip() for p in latest["evidence"]))
                body.append(f'- **{topic} · {label}（{state}）**　{latest["text"]}　{cites} · {link}')
            else:
                history.append("此议题含待核事件，以上分类为草稿标注。")
                body.append(f"- {topic} · 事件待核　{link}")
                withheld += 1
        body.append("")
    for kind, lines in groups.items():
        if lines:
            body.extend(["## " + kinds[kind], ""])
            if kind == "action":
                body.extend(["| 事项 | 负责人 | 期限 | 依据 |", "|---|---|---|---|"])
            if kind == "metric":
                body.extend(["| 指标 | 数值 | 范围或口径 | 依据 |", "|---|---|---|---|"])
            body.extend([*lines, ""])

    audit = ["# 核对记录", "", f"来源：{ledger['source']}。时间对应原录音；无时间的文字按段编号。", ""]
    if diarization is not None:
        audit.extend(["## 说话人时间线", ""])
        for turn in diarization["turns"]:
            speaker = turn["speaker"]
            who = f"{speaker}（用户确认：{names[speaker]}）" if speaker in names else speaker
            span = locate({"id": speaker, **turn})
            if media_url:
                span = f'[{span}]({media_url}#t={turn["start"]},{turn["end"]})'
            audit.append(f"- {span} · {who}")
        if not diarization["turns"]:
            audit.append("未检测到可归属的发言。")
        audit.append("")
    if history:
        audit.extend(["## 决策时间线", "", *history])
    audit.extend(["独立 NLI：" + ("已启用（检查通过宿主审核的条目）" if os.getenv("ECHOQUILL_NLI_MODEL") else "未启用"), ""])
    audit.extend(["## 逐事实证据核验", "", *checks])
    if unknown_owners:
        body.extend(["## 未明确的信息", "", *unknown_owners.values(), ""])
    if background:
        body.extend(["## 尚有歧义", "", *background, ""])
    if flagged:
        body.extend(["## 关键事实待复核", ""])
        for label, cites, numbers in flagged.values():
            body.append(f'- {label}（条目 {", ".join(numbers)}）　{cites} · [核验详情]({AUDIT}#review-{numbers[0]})')
        body.append("")
    if withheld or corrected:
        body[0] = f"# {mode_name}"
    if withheld:
        body.extend([f"有 {withheld} 项未列入正式结论，详见[逐事实证据核验]({AUDIT})。", ""])
    differences = [citation(row, names) for row in segments.values()
                   if row.get("second_pass", {}).get("status") == "disagree" and row["id"] not in alerted_segments]
    if differences:
        audit.extend(["## 其余复识差异", "", "、".join(differences), ""])
    if ledger.get("origin", {}).get("second_pass", {}).get("strategy") == "task":
        pending = [citation(row, names) for row in segments.values() if row.get("second_pass", {}).get("status")
                   in {"failed", "over_budget", "time_budget", "empty"}]
        if pending:
            audit.extend(["## 尚待复听的片段", "", "、".join(pending), ""])
    review = []
    for key, row in segments.items():
        audit.extend([f'<a id="{key}"></a>', f"### {key} · {locate(row)}" if row["start"] is not None else f"### {key}",
                      "", f'原转写　{row["raw"]}', ""])
        if diarization is not None and "attribution" in row:
            attribution = row["attribution"]
            labels = {"overlap": "多人重叠", "change": "段内换人", "unknown": "归属不明", "single": "单一发言人"}
            who = "、".join(f"{k}（{names[k]}）" if k in names else k for k in attribution["speakers"])
            audit.extend([f'发言归属　{labels[attribution["status"]]}　{who}'.rstrip(), ""])
        if media_url and row["start"] is not None:
            audit.extend([f'[回听这一段]({media_url}#t={row["start"]},{row["end"]})', ""])
        second = row.get("second_pass")
        if second:
            statuses = {"agree": "两次一致", "disagree": "两次有差异，请回听", "empty": "未识别到文本",
                        "unavailable": "模型不可用", "no_model": "未配置更强模型",
                        "time_budget": "时间预算用尽，请回听", "over_budget": "超出本次复识时长", "failed": "片段复识失败"}
            model = ledger["origin"]["second_pass"]["model"] or "未配置"
            audit.extend([f'局部复识（{model}） · {statuses[second["status"]]} · '
                          + "、".join(second["reasons"]), ""])
            if second.get("text"):
                audit.extend([f'复识候选　{second["text"]}', ""])
        amended = row["raw"]
        for start, stop, before, after, why in sorted(edits[key], reverse=True):
            if after:
                amended = amended[:start] + after + amended[stop:]
                audit.extend([f"- 已勘误　“{before}” → “{after}”。{why}", ""])
            else:
                review.append((key, before, why))
                audit.extend([f"- 待核　“{before}”。{why}", ""])
        if amended != row["raw"]:
            audit.extend([f"校订稿　{amended}", ""])
        if row.get("cues"):
            audit.extend(["识别器提示复听　" + "、".join(row["cues"]), ""])
    for key, ref in refs.items():
        audit.extend([f'<a id="{key}"></a>', f"### {key} · {ref['file']}", "", ref["raw"], ""])
    if review:
        body.extend(["## 需要核实", ""])
        for key, word, why in review:
            body.append(f"- “{word}”：{why}　{citation(segments[key], names)}")
        body.append("")
    body.append(f"[查看原转写与勘误依据]({AUDIT})")
    return mode_name, "\n".join(body).strip() + "\n", "\n".join(audit).strip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("draft", type=Path)
    parser.add_argument("output", type=Path, help="用于本次成品的新目录")
    parser.add_argument("--audio", type=Path, help="核对记录要链接的本地原录音")
    args = parser.parse_args()
    try:
        def read(path):
            return json.loads(path.read_text(encoding="utf-8-sig"))
        dest = args.output.resolve()
        ledger = read(args.ledger)
        media_url = None
        if args.audio:
            media = args.audio.resolve(strict=True)
            if not media.is_file():
                raise ValueError("音频路径不是文件")
            if ledger["origin"]["engine"] == "faster-whisper" and media.name != ledger["source"]:
                raise ValueError("音频文件名与转写底稿不一致")
            try:
                media_url = urlquote(Path(os.path.relpath(media, dest)).as_posix(), safe="/")
            except ValueError:  # Windows paths on different drives
                media_url = media.as_uri()
        name, body, audit = render(ledger, read(args.draft), media_url)
        if dest.exists():
            raise ValueError("输出目录已存在，请选择新目录")
        dest.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=dest.parent) as temp:
            stage = Path(temp) / "publish"
            stage.mkdir()
            (stage / f"{name}.md").write_text(body, encoding="utf-8")
            (stage / AUDIT).write_text(audit, encoding="utf-8")
            stage.rename(dest)
        print(dest / f"{name}.md")
    except (ValueError, AttributeError, KeyError, TypeError, OSError) as e:
        sys.exit(f"未能生成记录：{e}")


if __name__ == "__main__":
    main()
