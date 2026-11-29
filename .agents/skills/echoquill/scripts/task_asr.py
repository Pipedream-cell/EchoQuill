"""Recheck audio cited by consequential facts in an editorial draft."""
import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
import time
from pathlib import Path

from relisten import PATTERNS, RATE, normalized, words

IMPORTANCE = {"decision": 1, "decision_event": 1, "metric": 1, "risk": .95, "open": .9,
              "action": .95, "next": .95, "finding": .85, "concept": .8, "practice": .75}
MIXED = re.compile(r"[a-zA-Z]{2,}[\u3400-\u9fff]|[\u3400-\u9fff][a-zA-Z]{2,}")
REPEAT = re.compile(r"\b(\w{2,})(?:\s+\1){2,}\b|([\u3400-\u9fff]{2,})\2\2", re.I)


def audio_hash(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def risk(row, quote, terms):
    # Align probabilities to the cited words, including when ASR emits leading spaces.
    tokens = row["words"]
    joined = "".join(w["word"] for w in tokens)
    start = joined.find(quote)
    if start < 0 or joined.count(quote) != 1:
        relevant = []  # lexical signals below remain available
    else:
        relevant = []
        offset = 0
        for w in tokens:
            end = offset + len(w["word"])
            if end > start and offset < start + len(quote) and any(c.isalnum() for c in w["word"]):
                relevant.append(w)
            offset = end
    uncertainty = 1 - min((w["probability"] for w in relevant), default=1)
    reasons = ["低置信词"] if uncertainty > .45 else []
    if reasons:
        labels = [k for k, pattern in PATTERNS.items() if pattern.search(quote)]
        labels += ["指定术语" for term in terms if term.casefold() in quote.casefold()]
        if labels:
            uncertainty += .2
            reasons.extend(labels)
    for pattern, label in [(MIXED, "中英文词粘连"), (REPEAT, "异常重复")]:
        if pattern.search(quote):
            uncertainty = max(uncertainty, .85)
            reasons.append(label)
    return min(1, uncertainty), list(dict.fromkeys(reasons))


def plan(ledger, draft, threshold, terms):
    rows = {r["id"]: r for r in ledger["segments"]}
    selected = {}
    for number, item in enumerate(draft["items"], 1):
        importance = IMPORTANCE.get(item["kind"], .3)
        for proof in item["evidence"]:
            key, quote = proof["id"], proof["quote"]
            row = rows[key]
            if not quote.strip() or quote not in row["raw"]:
                raise ValueError(f"{key} 引文无效")
            uncertainty, reasons = risk(row, quote, terms)
            score = round(importance * uncertainty, 6)
            if score >= threshold and reasons:
                entry = selected.setdefault(key, {"id": key, "score": 0, "facts": []})
                entry["score"] = max(entry["score"], score)
                entry["facts"].append(dict(item=number, kind=item["kind"], quote=quote, importance=importance,
                                           uncertainty=uncertainty, reasons=reasons))
    return sorted(selected.values(), key=lambda e: (-e["score"], e["id"]))


def worker():
    job = json.load(sys.stdin)
    from faster_whisper import WhisperModel
    from faster_whisper.audio import decode_audio
    audio = decode_audio(job["audio"], sampling_rate=RATE)
    model = WhisperModel(job["model"], device="cpu", compute_type="int8", cpu_threads=4,
                         local_files_only=job["offline"])
    for clip in job["clips"]:
        parts, _ = model.transcribe(audio[clip["left"]:clip["right"]], language=job["language"],
                                   word_timestamps=True, beam_size=5, vad_filter=False,
                                   condition_on_previous_text=False)
        parts = list(parts)
        # Compare only words centered in the target segment, excluding padding.
        aligned = [w for part in parts for w in words(part, clip["left"]/RATE)
                   if clip["start"] <= (w["start"] + w["end"])/2 < clip["end"]]
        print(json.dumps(dict(id=clip["id"], text="".join(w["word"] for w in aligned).strip(),
                              words=aligned)), flush=True)


def run(ledger, draft, args):
    begin = time.monotonic()
    origin = ledger["origin"]
    meta = origin.get("task_input")
    if not meta or "second_pass" in origin:
        raise ValueError("需要用 prepare.py --task-ready 生成的新首轮音频底稿")
    if audio_hash(args.audio) != meta["sha256"]:
        raise ValueError("音频与首轮底稿不匹配")
    entries = plan(ledger, draft, args.threshold, args.term)
    rows = {r["id"]: r for r in ledger["segments"]}
    remaining = int(meta["samples"] * args.audio_ratio)
    clips = []
    for entry in entries:
        row = rows[entry["id"]]
        left = max(0, round((row["start"]-.6)*RATE))
        right = min(meta["samples"], round((row["end"]+.6)*RATE))
        status = "over_budget"
        if 0 < right-left <= remaining:
            remaining -= right-left
            clips.append(dict(id=row["id"], left=left, right=right, start=row["start"], end=row["end"]))
            status = "time_budget"
        row["second_pass"] = dict(status=status, score=entry["score"], facts=entry["facts"],
                                  reasons=list(dict.fromkeys(r for f in entry["facts"] for r in f["reasons"])))
    limit = meta["first_seconds"] * args.time_ratio
    timeout = limit - (time.monotonic()-begin)
    if clips and timeout > 0:
        job = dict(audio=str(args.audio), model=args.model, offline=args.offline, language=origin["language"], clips=clips)
        try:
            proc = subprocess.run([sys.executable, __file__, "--worker"], input=json.dumps(job).encode(),
                                  capture_output=True, timeout=timeout)
            output = proc.stdout
            if proc.returncode:
                for clip in clips:
                    rows[clip["id"]]["second_pass"].update(status="failed",error=proc.stderr.decode(errors="replace")[-800:])
        except subprocess.TimeoutExpired as exc:
            output = exc.stdout or b""
        for line in output.splitlines(keepends=True):
            if not line.endswith(b"\n"):
                continue
            result = json.loads(line)
            row = rows[result["id"]]
            text = result["text"]
            status = "empty" if not text else ("agree" if normalized(text)==normalized(row["raw"]) else "disagree")
            row["second_pass"].update(text=text, words=result["words"], status=status)
    origin["second_pass"] = dict(strategy="task", model=Path(args.model).name, threshold=args.threshold,
                                 candidates=len(entries), admitted=len(clips), audio_ratio=args.audio_ratio,
                                 admitted_audio_seconds=sum(c["right"]-c["left"] for c in clips)/RATE,
                                 time_limit_seconds=limit, elapsed_seconds=time.monotonic()-begin)
    return ledger


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("audio", "source", "draft", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--model", default="small")
    parser.add_argument("--threshold", type=float, default=.6)
    parser.add_argument("--audio-ratio", type=float, default=.05)
    parser.add_argument("--time-ratio", type=float, default=.15)
    parser.add_argument("--term", action="append", default=[])
    parser.add_argument("--offline", action="store_true")
    a = parser.parse_args()
    if not (0<a.threshold<=1 and 0<=a.audio_ratio<=1 and math.isfinite(a.time_ratio) and a.time_ratio>=0):
        parser.error("风险阈值或预算无效")
    if a.output.exists():
        parser.error("请选择新的输出路径")
    try:
        ledger, draft = (json.loads(p.read_text(encoding="utf-8-sig")) for p in (a.source,a.draft))
        result = json.dumps(run(ledger, draft, a), ensure_ascii=False, indent=2, allow_nan=False)
        a.output.parent.mkdir(parents=True, exist_ok=True)
        with a.output.open("x", encoding="utf-8") as f:
            f.write(result)
    except (KeyError, TypeError, ValueError, OSError) as e:
        parser.exit(1, f"任务复识失败：{e}\n")


if __name__ == "__main__":
    if sys.argv[1:] == ["--worker"]:
        worker()
    else:
        main()
