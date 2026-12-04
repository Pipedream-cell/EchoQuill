# Independent entailment review

The optional second reviewer is a frozen multilingual DeBERTa natural language inference classifier. It runs on CPU and receives a premise and a hypothesis. Each paraphrase is compared with a sentence selected by lexical overlap, then with its neighbours and the last cited sentence in transcript order. The source log records the excerpts used. Exact single-sentence context quotations skip inference.

From the installed skill directory, run:

```sh
python -m pip install onnxruntime tokenizers numpy
python scripts/download_nli.py /path/to/echoquill-nli
```

Set `ECHOQUILL_NLI_MODEL` to that directory in the environment of the process running the skill. For PowerShell use `$env:ECHOQUILL_NLI_MODEL = 'D:/models/echoquill-nli'`. On macOS or Linux use `export ECHOQUILL_NLI_MODEL=/path/to/echoquill-nli`. Then use the usual render or project-memory commands. No extra model calls are sent to the host. Without that setting, the legacy host review remains active. With the setting, missing weights or dependencies fail the operation.

Host-rejected items stay withheld. v1.54 separates evidence from impact. A supported wider window can resolve an insufficient focus if no other conflict remains. Unsupported notes stay in the audit. Lower-impact ambiguity gets a source pointer. High-impact model disagreements and conflicting ASR readings go into the critical review batch and stay out of formal conclusions. A single explicit, isolated budget approval can be repaired to the exact cited wording and rechecked. A narrow rule can withhold an explicit approval whose normalized yuan amount conflicts with the cited approval, or an explicit English task assignment with a different named owner. Other structured fields retain the host review and existing timeline and citation checks. Exact formats and limited sentence windows leave gaps, particularly for later corrections outside the citations. Review flagged notes and the original timeline before relying on them.

The installer fetches three checksum-pinned files. Model card and model terms: [MoritzLaurer/mDeBERTa-v3-base-mnli-xnli](https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli/tree/8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c). Model weights are distributed separately from the skill ZIP.

Later transcript sentences outside the citations can flag a current claim when a reversal cue and topic tokens overlap. Historic decision events use the timeline. Critical items have a source-linked review entry. SQLite retains their findings in the disputes query and excludes them from current-state replay. Lexical matching can miss implicit references or flag unrelated revisions.

In v1.55, an independent structured check can resolve the model’s abstention for a narrow supported format: explicit target and latest publication dates from a cited resolution, or distinct facts in FOMC-style minutes (personal preference, adopted target range, reserve balance rate, or formal dissent). Ambiguous evidence, unsupported formats, explicit contradictions, unassessed model input, and timeline or ASR conflicts do not become verified through these checks. These checks do not treat missing vote data as unanimity.
