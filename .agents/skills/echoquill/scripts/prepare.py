"""Build a source ledger from local speech, Whisper JSON, SRT, or plain text."""
import argparse
import json
import math
import os
import re
import sys
import time
from pathlib import Path

from relisten import RATE, THRESHOLD, relisten, words

AUDIO = {".wav", ".mp3", ".m4a", ".flac", ".ogg", ".opus", ".aac", ".mp4", ".webm", ".wma"}
STAMP = re.compile(r"(\d{1,3}):([0-5]\d):([0-5]\d)[,.](\d{3})")


def seconds(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError(f"时间无效：{value!r}")
    return round(value, 3)


def segment(text, start=None, end=None, cues=()):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("转写片段缺少正文")
    if (start is None) != (end is None):
        raise ValueError("片段须同时提供起止时间")
    if start is not None:
        start, end = seconds(start), seconds(end)
        if end < start:
            raise ValueError("片段结束时间早于开始时间")
    return dict(raw=text.strip(), start=start, end=end, cues=list(cues))


def from_stamp(value):
    m = STAMP.fullmatch(value)
    if not m:
        raise ValueError(f"非法字幕时间：{value}")
    h, minute, sec, ms = map(int, m.groups())
    return h * 3600 + minute * 60 + sec + ms / 1000


def read_srt(text):
    for block in re.split(r"\n[ \t]*\n", text.strip()):
        lines = block.splitlines()
        if lines[0].strip().isdigit():
            lines.pop(0)
        if len(lines) < 2 or "-->" not in lines[0]:
            raise ValueError(f"无法识别字幕块：{block[:45]}")
        left, right = lines[0].split("-->", 1)
        yield segment(" ".join(lines[1:]), from_stamp(left.strip()), from_stamp(right.strip().split()[0]))


def text_chunks(text):
    for line in text.splitlines():
        line = line.strip()
        while len(line) > 650:
            breaks = list(re.finditer(r"[。！？.!?；;]\s*|\s+", line[:650]))
            cut = breaks[-1].end() if breaks else 650
            yield line[:cut].strip()
            line = line[cut:].strip()
        if line:
            yield line


def transcribe(path, args):
    from faster_whisper import WhisperModel
    from faster_whisper.audio import decode_audio

    def load_model(name):
        return WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=4,
                            local_files_only=args.offline)

    started = time.monotonic()
    audio = decode_audio(str(path), sampling_rate=RATE)
    model = load_model(args.model)
    stream, info = model.transcribe(audio, language=None if args.language == "auto" else args.language,
                                   word_timestamps=True, vad_filter=True, beam_size=5)
    rows = []
    for part in stream:
        if not part.text.strip():
            continue
        tokens = words(part)
        cues = [w["word"].strip() for w in tokens if w["probability"] < THRESHOLD
                and any(c.isalnum() for c in w["word"])]
        row = segment(part.text, part.start, part.end, dict.fromkeys(cues))
        row["words"] = tokens
        rows.append(row)
    del stream, model
    meta = {"engine": "faster-whisper", "model": Path(args.model).name, "language": info.language}
    if getattr(args, "task_ready", False):
        from task_asr import audio_hash
        meta["task_input"] = dict(samples=len(audio), first_seconds=time.monotonic()-started, sha256=audio_hash(path))
    elif args.second_model and not args.no_second_pass:
        meta["second_pass"] = relisten(rows, audio, info.language, args.second_model, load_model,
                                       args.term, args.second_pass_seconds)
    if getattr(args, "diarize", None):
        from speakers import diarize
        meta["diarization"] = diarize(audio, rows, args.diarize, args.num_speakers)
    return rows, meta


def load(path, args):
    suffix = path.suffix.lower()
    if suffix in AUDIO:
        return transcribe(path, args)
    text = path.read_text(encoding="utf-8-sig")
    if getattr(args, "w3c_css_agenda", False):
        if suffix not in {".html", ".htm"}:
            raise ValueError("--w3c-css-agenda 只接受已保存的 W3C CSS 纪要 HTML")
        from css_agenda_import import FORMAT, parse
        return parse(text), {"engine": FORMAT}
    if suffix == ".srt":
        return list(read_srt(text)), {"engine": "SRT"}
    if suffix == ".json":
        data = json.loads(text)
        entries = data.get("segments") if isinstance(data, dict) else None
        if not isinstance(entries, list):
            raise ValueError("Whisper JSON 需包含 segments 数组")
        return [segment(e["text"], e["start"], e["end"]) for e in entries if e["text"].strip()], {"engine": "Whisper JSON"}
    if suffix in {".txt", ".md"}:
        return [segment(chunk) for chunk in text_chunks(text)], {"engine": "text"}
    raise ValueError(f"不支持的输入类型：{suffix}")


def prepare(path, args):
    rows, meta = load(path, args)
    if not rows:
        raise ValueError("没有可整理的语音或文字")
    for i, row in enumerate(rows, 1):
        row["id"] = f"S{i:04d}"
    references = []
    for ref in args.reference:
        for line in text_chunks(ref.read_text(encoding="utf-8-sig")):
            references.append({"id": f"R{len(references)+1:04d}", "raw": line, "file": ref.name})
    return {"version": 1, "source": path.name, "origin": meta, "segments": rows, "references": references}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    here = Path(__file__).resolve()
    project_model = next((d / ".models/faster-whisper-base" for d in here.parents
                          if (d / ".models/faster-whisper-base/model.bin").is_file()), None)
    p.add_argument("--model", default=os.getenv("ECHOQUILL_MODEL") or str(project_model or "base"))
    p.add_argument("--diarize", type=Path, nargs=2, metavar=("SEGMENTATION_ONNX", "EMBEDDING_ONNX"),
                   help="使用两个本地模型分离说话人")
    p.add_argument("--num-speakers", type=int, help="仅在已知人数时指定；默认自动聚类")
    p.add_argument("--task-ready", action="store_true", help="为草稿驱动复识保留首轮预算与音频指纹")
    p.add_argument("--second-model", default=os.getenv("ECHOQUILL_SECOND_MODEL"), help="复识模型名称或本地目录")
    p.add_argument("--no-second-pass", action="store_true", help="仅做首轮识别")
    p.add_argument("--second-pass-seconds", type=int, default=90, help="每份录音的复识音频秒数上限")
    p.add_argument("--term", action="append", default=[], help="重点核对的人名或术语，可重复")
    p.add_argument("--language", default="auto", help="例如 zh、en 或 auto")
    p.add_argument("--offline", action="store_true", help="仅使用本地模型")
    p.add_argument("--w3c-css-agenda", action="store_true", help="按官方 CSSWG HTML 议程节导入本地文件")
    p.add_argument("--reference", type=Path, action="append", default=[], help="用于勘误的 UTF-8 议程、术语表或人员名单，可重复")
    args = p.parse_args()
    if args.w3c_css_agenda and args.input.suffix.lower() not in {".html", ".htm"}:
        p.error("--w3c-css-agenda 只接受 HTML")
    if args.diarize and args.input.suffix.lower() not in AUDIO:
        p.error("--diarize 需要原始音视频输入")
    if args.num_speakers is not None and (not args.diarize or args.num_speakers < 1):
        p.error("--num-speakers 需要开启分离且人数为正整数")
    if args.second_pass_seconds < 0 or any(not term.strip() for term in args.term):
        p.error("复识时长须非负，重点词须为非空文本")
    if args.input.suffix.lower() in AUDIO and args.second_model and not args.no_second_pass:
        if Path(args.model).resolve() == Path(args.second_model).resolve():
            p.error("请选择不同于首轮的更强复识模型")
    if args.output.exists():
        p.exit(2, "目标文件已存在，请选择新路径。\n")
    try:
        result = prepare(args.input, args)
        for row in result["segments"]:
            second = row.get("second_pass", {})
            if second.get("status") in {"unavailable", "failed"}:
                print(f"{row['id']} 复识失败，已保留首轮结果：{second['error']}", file=sys.stderr)
                break
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2, allow_nan=False)
        print(f"{len(result['segments'])} 个来源片段，已保存至 {args.output}")
    except (ValueError, TypeError, IndexError, KeyError, OSError, RuntimeError, ImportError) as e:
        sys.exit(f"无法建立转写底稿：{e}")


if __name__ == "__main__":
    main()
