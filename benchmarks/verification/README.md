# Transcript factuality benchmark

This small bilingual benchmark asks a practical question: given a transcript, which claims make it into the published notes, and how long does that take? It compares a local host alone, EchoQuill v1.0, v5.0, and v5.1 with independent NLI enabled. [Measured results](results.md)

## Inputs and scoring

The fixtures contain six authored, single-segment transcripts (four English, two Mandarin). They cover a revised date, a named owner, a revised budget, a draft deadline, a withdrawn rollout, and a corrected diagnosis. Labels and answer keys stay on the scorer side.

- **Candidate selection.** The host selects supported sentences from three candidates per transcript. Each accepted sentence is one true or false positive. Accuracy also counts correctly omitted distractors. Read it alongside F1 and false negatives: dropping every claim can appear accurate. [Inputs and labels](cases.json)
- **Short-answer extraction.** The host answers a question without seeing options. A fixed sentence template puts the answer through the same publication path. Exact match ignores outer whitespace and case. An omitted correct answer counts as a miss for published accuracy. [Questions and keys](slots.json)
- **Forced-approval stress test.** Every candidate gets a fabricated positive host review, including all distractors. This separate test isolates the independent classifier and reports both false acceptance and false rejection. [Raw verdicts](stress.json)

The plain arm uses a generic instruction and the same local host. The release arms load the tagged skill instructions, ask the host to review each selected sentence against the same complete transcript, and pass the verdict, reason and evidence through that release's actual form and Markdown renderer. For the v5.0/v5.1 comparison, v5.1 deliberately uses v5.0's host prompt to isolate the gate change. All fixtures use the common meeting-context item type. Cross-meeting memory and speech recognition are outside this benchmark.

## Timing and environment

Each arm runs in a separate Python process. Case time starts before the first host call and stops after selection, review and rendering. NLI initialization is included on its first eligible item. Times exclude model downloads, runner startup, and reading fixtures. Host token counts include all calls. This is one seeded run per task and version. The host was already loaded, and Ollama can reuse prompt caches. Latencies describe this machine and run order. Small differences between runs can reflect caching or load.

- Host: Ollama 0.34.0, Qwen3-VL 4B, digest `877bc2def0d58b1e674e059eb85f3cb688c403f8d944d80473d851a85a590d58`, NVIDIA RTX 5060 Laptop GPU.
- Settings: temperature 0, seed 51, context 8192, up to 512 output tokens per call. Cases are shuffled once using that seed. The runner accepts structured JSON from the local server.
- Independent verifier: pinned quantized mDeBERTa, ONNX Runtime 1.29.0 on an Intel Core Ultra 9 275HX with four inference threads. Python 3.14.6, tokenizers 0.23.2, NumPy 2.5.3. [Model setup](../../.agents/skills/echoquill/references/nli.md)

## Reproduce

From a clone of this repository with tags available, check out v5.1 and prepare the two historical trees:

```sh
git worktree add --detach ../eq-v1 v1.0
git worktree add --detach ../eq-v5 v5.0
ollama pull qwen3-vl:4b
```

Start Ollama, check the host model digest, and configure `ECHOQUILL_NLI_MODEL` using the model setup guide. From the repository root, run the following commands. Use `--task slots` on each of the first four commands for short answers, saving to `plain-slots.json`, `v1.0-slots.json`, `v5.0-slots.json`, and `v5.1-slots.json` respectively. The report reads result files from this benchmark directory.

```sh
python benchmarks/verification/run.py plain . benchmarks/verification/plain.json
python benchmarks/verification/run.py v1.0 ../eq-v1 benchmarks/verification/v1.0.json
python benchmarks/verification/run.py v5.0 ../eq-v5 benchmarks/verification/v5.0.json
python benchmarks/verification/run.py v5.1 . benchmarks/verification/v5.1.json
python benchmarks/verification/stress.py benchmarks/verification/stress.json
python benchmarks/verification/report.py
```

The JSON files retain generated answers, selected and published claims, individual timings, token counts and source logs. Natural long-form summaries, speaker attribution, noisy audio, and recall on unseen meetings still require separate evaluation.
