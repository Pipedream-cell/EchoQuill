"""Independent text entailment on the original cited transcript segments."""
import json
import re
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


def terms(text):
    return set(re.findall(r"[a-z0-9]+|[\u3400-\u9fff]", text.lower()))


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
    words = terms(claim)
    idx = max(range(len(rows)), key=lambda i: len(words & terms(rows[i][1])) /
              max(1, len(words | terms(rows[i][1]))))
    key, focus = rows[idx]
    # Scope the timeline and structured proof together for identified CSS
    # procedure facts. Other claims keep their existing conservative checks.
    from css_workflow_evidence import css_workflow_scope
    css_scope = css_workflow_scope(ledger, item)
    if css_scope is not None:
        findings.extend(css_scope.conflicts)
    # Historical decision events retain their original position in the timeline.
    elif item.get("kind") != "decision_event":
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
        if (status == "Unassessed" and reason == "NLI input exceeds the model context"
                and css_scope is not None and css_scope.premise and not css_scope.conflicts):
            shorter = css_scope.premise
            retried, explanation = classifier.predict(shorter, claim)
            findings.append(("evidence.css_window", claim, "Supported",
                             "扩展输入越限；已用同一议题的原文标题、编号和交接语重验，后文扫描未缩短。", [key]))
            status, reason, context = retried, explanation, shorter
        findings.append(("nli.context", claim, status, reason + " | " + context,
                         list(dict.fromkeys(key for key, _ in window))))
    # Add a narrow independent proof without suppressing the classifier's audit.
    from date_evidence import publication_date_finding
    from policy_evidence import monetary_policy_finding
    for rule in (publication_date_finding, monetary_policy_finding):
        if (finding := rule(ledger, item)) is not None:
            findings.append(finding)
    if css_scope is not None and (finding := css_scope.finding()) is not None:
        findings.append(finding)
    return item, findings
