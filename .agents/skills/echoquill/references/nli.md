# Independent entailment review

The optional second reviewer is a frozen multilingual DeBERTa natural language inference classifier. It runs on CPU and receives a premise and a hypothesis. Each paraphrase is compared with a sentence selected by lexical overlap, then with its neighbours and the last cited sentence in transcript order. The source log records the excerpts used. Exact single-sentence context quotations skip inference.

From the installed skill directory, run:

```sh
python -m pip install onnxruntime tokenizers numpy
python scripts/download_nli.py /path/to/echoquill-nli
```

Set `ECHOQUILL_NLI_MODEL` to that directory in the environment of the process running the skill. For PowerShell use `$env:ECHOQUILL_NLI_MODEL = 'D:/models/echoquill-nli'`. On macOS or Linux use `export ECHOQUILL_NLI_MODEL=/path/to/echoquill-nli`. Then use the usual render or project-memory commands. No extra model calls are sent to the host. Without that setting, the legacy host review remains active. With the setting, missing weights or dependencies fail the operation.

Host-rejected items stay withheld. The renderer groups ordinary meeting background with neutral or weak entailment under a single heading for inconclusive evidence. Each note retains its source link and the audit retains both model judgments. Contradictions, later reversals, overlength inputs and uncertain structured items still trigger individual review. A conservative text pattern also keeps explicit numeric, calendar and commitment cues in the individual review queue. The wording filter can miss paraphrases. A narrow rule can withhold an explicit approval whose normalized yuan amount conflicts with the cited approval, or an explicit English task assignment with a different named owner. Other structured fields retain the host review and existing timeline and citation checks. Exact formats and limited sentence windows leave gaps, particularly for later corrections outside the citations. Review flagged notes and the original timeline before relying on them.

The installer fetches three checksum-pinned files. Model card and model terms: [MoritzLaurer/mDeBERTa-v3-base-mnli-xnli](https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli/tree/8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c). Model weights are distributed separately from the skill ZIP.

Later transcript sentences outside the citations can flag a current claim when a reversal cue and topic tokens overlap. Historic decision events use the timeline. Disputed notes carry an inline marker. SQLite retains their findings in the disputes query and excludes them from current-state replay. Lexical matching can miss implicit references or flag unrelated revisions.
