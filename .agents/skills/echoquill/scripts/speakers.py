"""Local speaker diarization, temporal attribution and user-confirmed speaker names."""
import argparse
import json
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path


def activity(turns):
    changes = defaultdict(Counter)
    for turn in turns:
        key = turn["speaker"]
        changes[turn["start"]][key] += 1
        changes[turn["end"]][key] -= 1
    points = sorted(changes)
    active = Counter()
    labels = []
    for point in points:
        active.update(changes[point])
        active = +active
        labels.append(sorted(active))
    return points, labels


def attribution(start, end, points, labels):
    """Only assign a single speaker if the turn covers at least 60% of the interval."""
    i = max(0, bisect_right(points, start)-1)
    speakers = set()
    covered = 0
    overlap = False
    while i+1 < len(points) and points[i] < end:
        duration = min(end, points[i+1]) - max(start, points[i])
        if duration > 0 and labels[i]:
            covered += duration
            speakers.update(labels[i])
            overlap |= len(labels[i]) > 1
        i += 1
    if overlap:
        status = "overlap"
    elif len(speakers) > 1:
        status = "change"
    elif end > start and covered >= .6*(end-start) and speakers:
        status = "single"
    else:
        status = "unknown"
    return {"status": status, "speakers": sorted(speakers)}


def diarize(audio, rows, paths, count):
    try:
        import sherpa_onnx as sherpa
    except ImportError as exc:
        raise ValueError("说话人分离需要安装 sherpa-onnx==2.0.3") from exc
    seg, emb = [Path(p).resolve(strict=True) for p in paths]
    config = sherpa.OfflineSpeakerDiarizationConfig(
        segmentation=sherpa.OfflineSpeakerSegmentationModelConfig(
            pyannote=sherpa.OfflineSpeakerSegmentationPyannoteModelConfig(model=str(seg)), num_threads=2),
        embedding=sherpa.SpeakerEmbeddingExtractorConfig(model=str(emb), num_threads=2),
        clustering=sherpa.FastClusteringConfig(num_clusters=count or -1))
    if not config.validate():
        raise ValueError("说话人分离模型配置无效")
    engine = sherpa.OfflineSpeakerDiarization(config)
    if engine.sample_rate != 16000:
        raise ValueError("需要支持 16 kHz 音频的分割模型")
    segments = engine.process(audio).sort_by_start_time()
    turns = []
    names = {}
    for part in segments:
        start = max(0, round(part.start, 3))
        end = round(min(len(audio)/16000, part.end), 3)
        if end <= start:
            continue
        speaker = names.setdefault(part.speaker, f"Speaker {len(names)+1:02d}")
        turns.append(dict(start=start, end=end, speaker=speaker))
    points, labels = activity(turns)
    for row in rows:
        row["attribution"] = attribution(row["start"], row["end"], points, labels)
        for word in row.get("words", []):
            word["attribution"] = attribution(word["start"], word["end"], points, labels)
    return dict(engine="sherpa-onnx", version=sherpa.__version__, segmentation=seg.name, embedding=emb.name,
                requested_speakers=count, turns=turns, confirmed_names={})


def confirm(ledger, pairs):
    data = ledger["origin"].get("diarization")
    if data is None:
        raise ValueError("底稿没有说话人时间线")
    ids = {turn["speaker"] for turn in data["turns"]}
    updates = {}
    for pair in pairs:
        key, sep, name = pair.partition("=")
        name = name.strip()
        if key not in ids or not sep or not name or len(name.splitlines()) != 1 or key in updates:
            raise ValueError(f"无效或重复的确认项：{pair}")
        updates[key] = name
    data["confirmed_names"].update(updates)


def main():
    parser = argparse.ArgumentParser(description="将用户确认的说话人姓名写入一份新底稿")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--confirm", required=True, action="append", metavar="Speaker 01=姓名")
    args = parser.parse_args()
    try:
        ledger = json.loads(args.source.read_text(encoding="utf-8-sig"))
        confirm(ledger, args.confirm)
        text = json.dumps(ledger, ensure_ascii=False, indent=2, allow_nan=False)
        with args.output.open("x", encoding="utf-8") as f:
            f.write(text)
    except (KeyError, TypeError, ValueError, OSError) as exc:
        sys.exit(f"无法保存已确认姓名：{exc}")


if __name__ == "__main__":
    main()
