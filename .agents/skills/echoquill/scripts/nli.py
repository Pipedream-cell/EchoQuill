"""Independent text entailment on the original cited transcript segments."""
import json
import re
from collections import Counter
from math import log1p
from decimal import Decimal
from functools import lru_cache
from pathlib import Path


class EntailmentModel:
    def __init__(self, directory):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        root = Path(directory)
        self.tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
        self.tokenizer.no_truncation()
        self.tokenizer.no_padding()
        config = json.loads((root / "config.json").read_text(encoding="utf-8"))
        self.labels = {int(k): v.lower() for k, v in config["id2label"].items()}
        if set(self.labels.values()) != {"entailment", "neutral", "contradiction"}:
            raise ValueError("Expected an entailment, neutral and contradiction classifier")
        self.limit = min(512, config["max_position_embeddings"])
        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        self.session = ort.InferenceSession(str(root / "model_quantized.onnx"), options,
                                            providers=["CPUExecutionProvider"])

    def predict(self, premise, claim):
        import numpy as np

        pair = self.tokenizer.encode(premise, claim)
        if len(pair.ids) > self.limit:
            return "Unassessed", "NLI input exceeds the model context"
        values = {"input_ids": pair.ids, "attention_mask": pair.attention_mask,
                  "token_type_ids": pair.type_ids}
        feed = {x.name: np.array([values[x.name]], dtype=np.int64)
                for x in self.session.get_inputs()}
        logits = self.session.run(None, feed)[0][0]
        scores = np.exp(logits - logits.max())
        scores /= scores.sum()
        i = int(scores.argmax())
        label = self.labels[i]
        status = "Insufficient"
        if label == "entailment" and scores[i] >= 0.80:
            status = "Supported"
        elif label == "contradiction":
            status = "Contradicted"
        return status, f"Independent NLI: {label} ({scores[i]:.3f})"


@lru_cache(maxsize=1)
def model(directory):
    return EntailmentModel(directory)



# Only unambiguous, single-budget approval statements qualify for a numeric veto.
MONEY = r"(?:[¥￥]\s*)?(?P<number>\d+(?:,\d{3})*(?:\.\d+)?|[一二两三四五六七八九十])\s*(?P<scale>万)?\s*(?:元|yuan)?"
APPROVAL = re.compile(r"(?:(?:主持[：:]\s*)?(?:最终)?批准(?:的)?(?:项目)?预算(?:为)?|(?:the chair approved|the approved budget is)\s+)" + MONEY + r"[。.!！]?", re.I)
BUDGET = re.compile(r"(?:项目)?预算为\s*" + MONEY + r"[。.]?")


def amount(match):
    raw = match["number"].replace(",", "")
    digits = dict(zip("一二两三四五六七八九", "1223456789"))
    return Decimal(digits.get(raw, '10' if raw == '十' else raw)) * (10000 if match["scale"] else 1)


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[。！？!?])|(?<=\.)\s+", text) if s.strip()]


def focus_index(claim, rows):
    # Weight rare terms (often names), exact numeric values and their units.
    # Normalize leading zeroes so that 05 and 5 share the same day token.
    def tokens(text):
        raw = re.findall(r"[a-z]+|[0-9]+(?:\.[0-9]+)?|[\u3400-\u9fff]", text.lower())
        return {format(Decimal(t).normalize(), "f") if t[0].isdigit() else t for t in raw}

    query = tokens(claim)
    named = {w.lower() for w in re.findall(r"\b[A-Z][a-z]+\b", claim)} - {
        "the", "a", "an", "only", "nobody", "no", "discussion", "voting"}

    documents = [tokens(text) for _, text in rows]
    counts = Counter(t for doc in documents for t in doc)
    def score(i):
        doc = documents[i]
        shared = query & doc
        lexical = sum(log1p(len(rows) / counts[t]) * (2 if any(c.isdigit() for c in t) else 1)
                   for t in sorted(shared)) / (1 + 0.01 * len(doc))
        return len(named & doc), lexical

    return max(range(len(rows)), key=score)


def gate(directory, ledger, item, findings):
    cited = {p["id"] for p in item["evidence"]}
    rows = [(r["id"], sentence) for r in ledger["segments"] if r["id"] in cited
            for sentence in sentences(r["raw"])]
    claim = item["text"]
    # Compare only explicit subject/verb/object assignments with the same task.
    for base, verb in (("write", "writes"), ("send", "sends"), ("review", "reviews")):
        task = re.fullmatch(r"([A-Z][a-z]+) (?:will " + base + "|" + verb + r") (the [a-z ]+)\.", claim)
        if not task:
            continue
        matches = [(key, m[1]) for key, sentence in rows
                   if (m := re.fullmatch(r"([A-Z][a-z]+) " + verb + " " +
                                         re.escape(task[2]) + r"\.", sentence))]
        task_mentions = sum(task[2].lower() in sentence.lower() for _, sentence in rows)
        if len(matches) == 1 and task_mentions == 1 and matches[0][1] != task[1]:
            findings.append(("owner", claim, "Contradicted",
                             "Cited assignment names " + matches[0][1], [matches[0][0]]))
            return None, findings
    approval = APPROVAL.fullmatch(claim.strip())
    if item.get("event") == "approve":
        approval = approval or BUDGET.fullmatch(claim.strip())
    amounts = [(key, sentence, amount(m)) for key, sentence in rows
               if (m := APPROVAL.fullmatch(sentence))]
    if approval and len(amounts) == 1:
        key, sentence, approved = amounts[0]
        if amount(approval) != approved:
            findings.append(("budget", claim, "Contradicted", "Explicit approval: " + sentence, [key]))
            return None, findings
        findings.append(("budget", claim, "Supported", "Matched the cited approval amount", [key]))

    if not rows:
        raise ValueError("No cited source sentences")
    # Compare the most relevant sentence with its chronological context. A model
    # disagreement flags the claim for inspection, even if another window agrees.
    idx = focus_index(claim, rows)
    key, focus = rows[idx]
    # Historical decision events retain their original position in the timeline.
    if item.get("kind") != "decision_event":
        def tokens(t):
            english = set(re.findall(r"[a-z]{3,}", t.lower())) - {
                "the", "and", "was", "were", "will", "with", "that", "for", "approved"}
            return english | set(re.findall(r"(?=([\u3400-\u9fff]{2}))", t))
        reversals = re.compile(r"\b(?:cancel(?:led|ed)?|revok(?:e|ed)|retract(?:ed)?|replac(?:e|ed)|instead)\b|撤销|撤回|取消|改为|取代", re.I)
        after_focus = False
        for row in ledger["segments"]:
            for later in sentences(row["raw"]):
                if after_focus and reversals.search(later) and tokens(claim) & tokens(later):
                    findings.append(("temporal.later", claim, "Ambiguous", later, [row["id"]]))
                if row["id"] == key and later == focus:
                    after_focus = True
    from minute_facts import compare
    result = compare(item, rows, ledger["segments"])
    if result is not None:
        status, reason, source_id = result
        findings.append(("nli.typed", claim, status, reason, [source_id]))
        return item, findings
    if len(rows) == 1 and focus == claim and item.get("kind") == "context":
        findings.append(("quote", claim, "Supported", "Exact cited sentence", [key]))
        return item, findings
    classifier = model(directory)
    status, reason = classifier.predict(focus, claim)
    findings.append(("nli.focus", claim, status, reason + " | " + focus, [key]))
    if len(rows) > 1:
        window = rows[max(0, idx-1):idx+2]
        if window[-1] != rows[-1]:
            window = [*window, rows[-1]]
        context = " ".join(sentence for _, sentence in window)
        status, reason = classifier.predict(context, claim)
        findings.append(("nli.context", claim, status, reason + " | " + context,
                         list(dict.fromkeys(key for key, _ in window))))
    return item, findings
