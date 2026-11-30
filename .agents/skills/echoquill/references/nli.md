# Independent entailment review (v5.1)

The optional second reviewer is a frozen multilingual DeBERTa natural language inference classifier. It runs on CPU and receives a premise and a hypothesis. The premise is assembled from the original, complete cited segments in transcript order. The hypothesis is the proposed note, with additional checks binding its owner, due date, value, scope, decision status and progress fields when present.

From the installed skill directory, run:

```sh
python -m pip install onnxruntime tokenizers numpy
python scripts/download_nli.py /path/to/echoquill-nli
```

Set `ECHOQUILL_NLI_MODEL` to that directory in the environment of the process running the skill. For PowerShell use `$env:ECHOQUILL_NLI_MODEL = 'D:/models/echoquill-nli'`. On macOS or Linux use `export ECHOQUILL_NLI_MODEL=/path/to/echoquill-nli`. Then use the usual render or project-memory commands. No extra model calls are sent to the host. Without that setting, the legacy host review remains active. With the setting, missing weights or dependencies fail the operation.

Only items passing existing checks go to NLI. A neutral result, a contradiction, an input exceeding 512 tokens, or entailment below 0.80 withholds the item. Search the source log for `nli.text` to see the decision and cited IDs. The threshold is an operating choice, not calibrated accuracy. A high score can still miss reversed decisions, mixed-language text, wrong numbers or an omitted later correction. Review source audio for recognition errors.

The installer fetches three checksum-pinned files. Model card and model terms: [MoritzLaurer/mDeBERTa-v3-base-mnli-xnli](https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli/tree/8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c). Model weights are distributed separately from the skill ZIP.
