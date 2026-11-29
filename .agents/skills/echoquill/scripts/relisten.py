"""Select uncertain critical speech and re-decode only its source intervals."""
import re
from pathlib import Path

RATE = 16000
THRESHOLD = 0.55
PATTERNS = {
    "金额或数量": re.compile(r"\d|[零一二两三四五六七八九十百千万亿兩萬億]+(?:元|块|塊|万|萬|个|個|号|號)|[¥￥$€]|预算|預算|\b(?:budget|dollars?|thousand|million|hundred)\b", re.I),
    "日期": re.compile(r"周[一二三四五六日天]|週[一二三四五六日天]|星期|明天|月底|号前|\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|tomorrow|deadline)\b", re.I),
    "否定": re.compile(r"不|没|沒|否|暂缓|暫緩|取消|\b(?:no|not|never|cannot|cancelled|canceled)\b|n['’]t\b", re.I),
    "人名线索": re.compile(r"[\u4e00-\u9fff]{1,4}(?:负责|負責|老师|老師)|(?:由|请|請)[\u4e00-\u9fff]{2,4}|\b[A-Z][a-z]+\s+(?:will|owns|must)\b"),
}


def words(part, offset=0):
    return [dict(word=w.word, start=round(offset + w.start, 3), end=round(offset + w.end, 3),
                 probability=float(w.probability)) for w in part.words or []]


def signals(tokens, terms):
    reasons = set()
    probabilities = []
    for i, word in enumerate(tokens):
        if word["probability"] >= THRESHOLD or not any(c.isalnum() for c in word["word"]):
            continue
        window = "".join(w["word"] for w in tokens[max(i-3, 0):i+4])
        hits = {label for label, pattern in PATTERNS.items() if pattern.search(window)}
        hits.update("指定词：" + term for term in terms if term.casefold() in window.casefold())
        if hits:
            reasons.update(hits)
            probabilities.append(word["probability"])
    return sorted(reasons), min(probabilities, default=1)


def stronger_model(base):
    name = Path(base).name.lower().removeprefix("faster-whisper-").removesuffix(".en")
    return {"tiny": "base", "base": "small", "small": "medium", "medium": "large-v3"}.get(name)


def normalized(text):
    return " ".join(text.casefold().split()).rstrip("。.!！？?")


def relisten(rows, audio, language, model_name, load_model, terms, budget):
    candidates = []
    for index, row in enumerate(rows):
        reasons, confidence = signals(row["words"], terms)
        if reasons:
            row["second_pass"] = {"reasons": reasons}
            candidates.append((confidence, index))
    model = None
    load_error = None
    remaining = int(budget * RATE)
    for _, index in sorted(candidates):
        row = rows[index]
        record = row["second_pass"]
        left = min(len(audio), round(row["start"] * RATE))
        right = min(len(audio), round(row["end"] * RATE))
        size = right - left
        if not model_name:
            record["status"] = "no_model"
            continue
        if size <= 0:
            record["status"] = "empty"
            continue
        if size > remaining:
            record["status"] = "over_budget"
            continue
        if model is None and load_error is None:
            try:
                model = load_model(model_name)
            except Exception as exc:  # Optional backend may raise its own download/cache errors.
                load_error = str(exc)
        if load_error is not None:
            record.update(status="unavailable", error=load_error)
            continue
        remaining -= size
        try:
            stream, _ = model.transcribe(audio[left:right], language=language, word_timestamps=True,
                                         beam_size=5, vad_filter=False, condition_on_previous_text=False)
            parts = list(stream)
            candidate = "".join(p.text for p in parts).strip()
            status = "empty" if not candidate else (
                "agree" if normalized(candidate) == normalized(row["raw"]) else "disagree")
            record.update(status=status, text=candidate, words=[w for p in parts for w in words(p, left/RATE)])
        except Exception as exc:  # Preserve the first pass if decoding one crop fails.
            record.update(status="failed", error=str(exc))
    return {"model": Path(model_name).name if model_name else None, "budget_seconds": budget,
            "attempted_seconds": (int(budget * RATE) - remaining) / RATE,
            "candidates": len(candidates)}
