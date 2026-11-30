"""Independent text entailment on the original cited transcript segments."""
import json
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
            return "Insufficient", "NLI input exceeds the model context"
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


def gate(directory, ledger, item, findings):
    ids = list(dict.fromkeys(p["id"] for p in item["evidence"]))
    premise = "\n".join(row["raw"] for row in ledger["segments"] if row["id"] in ids)
    hypotheses = [("text", item["text"])]
    for key, label in (("owner", "Assigned to"), ("due", "Due by"), ("value", "Value"),
                       ("scope", "Applies to"), ("event", "Decision status"),
                       ("progress", "Task status")):
        if item.get(key):
            hypotheses.append((key, f'{item["text"]} {label}: {item[key]}.'))
    passed = True
    for field, hypothesis in hypotheses:
        status, reason = model(directory).predict(premise, hypothesis)
        findings.append(("nli." + field, hypothesis, status, reason, ids))
        passed &= status == "Supported"
    return item if passed else None, findings
