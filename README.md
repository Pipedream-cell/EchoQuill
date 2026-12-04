<div align="center">

# EchoQuill

<img src="assets/echoquill-banner.png" alt="EchoQuill — Evidence before confidence. Transcribe, verify, trace." width="100%">

**From conversations to verifiable knowledge.**

An evidence-grounded Agent Skill for meeting minutes, study notes, and decision tracking.

[![Version](https://img.shields.io/badge/version-v1.56-327d85)](https://github.com/Pipedream-cell/EchoQuill/tree/v1.56)
![Python](https://img.shields.io/badge/Python-3.10%2B-327d85)
![Agent Skill](https://img.shields.io/badge/Agent-Skill-327d85)
![Local ASR](https://img.shields.io/badge/ASR-local-327d85)
![SQLite Optional](https://img.shields.io/badge/SQLite-optional-327d85)

[Download v1.56 Skill](https://github.com/Pipedream-cell/EchoQuill/releases/download/v1.56/echoquill.zip) · [Quick Start](#quick-start) · [Examples](#examples) · [Architecture](#architecture) · [Evaluation](#evaluation)

</div>

**Choose your edition.** For a lecture or a talk, v1.0 turns the recording into study notes or a short report with source references. For meetings where owners, deadlines or budgets matter, v1.56 adds structured import for saved W3C CSS Working Group minutes, retaining the date, rate, and vote checks from v1.55. [v1.55 benchmark results](benchmarks/public-meetings/v1.55-policy-candidate.md). [Download the original v1.0 skill](https://github.com/Pipedream-cell/EchoQuill/releases/download/v1.0/echoquill.zip) · [v1.54 review results](benchmarks/public-meetings/v1.54.md)

---

A summary should help you act on a conversation — without losing the evidence behind it.

EchoQuill turns recordings, subtitles, and transcripts into structured documents with source references. It distinguishes decisions from proposals, checks the individual facts in a draft, and keeps unresolved details visible instead of guessing.

It runs as a skill inside your AI assistant. Speech recognition is local, and cross-meeting storage is optional.

## Why EchoQuill?

A meeting can contain several versions of the same decision. A fluent summary may obscure which version was actually approved.

Consider the project's [budget example](examples/budget-timeline/):

| Source position | Event | Amount |
| :--- | :--- | ---: |
| [05:12](examples/budget-timeline/notes/核对记录.md#S0001) | Initial proposal | ¥100,000 |
| [12:36](examples/budget-timeline/notes/核对记录.md#S0002) | Suggested reduction | ¥80,000 |
| [23:41](examples/budget-timeline/notes/核对记录.md#S0003) | Technical requirement | At least ¥90,000 |
| [45:02](examples/budget-timeline/notes/核对记录.md#S0004) | Final approval | **¥90,000** |

**Final decision: ¥90,000 — APPROVED.**

The earlier figures remain in the [decision timeline](examples/budget-timeline/notes/核对记录.md#timeline-D1), rather than being presented as concurrent approved budgets. This is a fictional demonstration with a reviewed draft, not an accuracy benchmark against other assistants.

EchoQuill is designed around three principles:

- **Evidence before confidence.** Important claims should point back to the source, and corrections should have a recorded reason.
- **Decisions have a history.** A proposal, a revision, and an approval are different events; later evidence can change the current outcome.
- **Uncertainty is information.** Missing evidence, ambiguous numbers, and unresolved questions belong in the record, not in invented answers.

## Quick Start

### 1. Install

Requirements: Python 3.10 or later and an assistant that can load local Agent Skills.

```bash
git clone https://github.com/Pipedream-cell/EchoQuill.git
cd EchoQuill
```

**Windows (PowerShell)**

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

**macOS / Linux**

```bash
sh install.sh
```

The installer targets `~/.codex/skills/echoquill` by default (or the skills directory under `CODEX_HOME`) and generates a sample note to check the installation.

| Option | Windows | macOS / Linux |
| :--- | :--- | :--- |
| Skip audio dependencies | `-TextOnly` | `--text-only` |
| Custom skill directory | `-SkillsDir "D:\MyAssistant\skills"` | `--skills-dir "/path/to/skills"` |

Alternatively, [download the v1.56 ZIP](https://github.com/Pipedream-cell/EchoQuill/releases/download/v1.56/echoquill.zip) and extract it into your assistant's skill directory, with `SKILL.md` inside the `echoquill` folder. For manual audio setup, install the pinned dependencies in the Python environment used by your assistant:

```bash
python -m pip install faster-whisper==1.2.1 av==15.1.0
```

The first audio run downloads the multilingual `base` model unless a suitable local model is already available. Set `ECHOQUILL_MODEL` to your existing model directory to reuse it.

### Optional: Import saved CSS Working Group minutes

With the terminal in the installed skill directory:

```bash
python scripts/prepare.py minutes.html source.json --w3c-css-agenda
```

This mode reads saved W3C CSSWG scribe HTML offline and preserves agenda boundaries. It is not a generic HTML or plain-text importer and does not authenticate the original download.

### 2. Try a sample — no speech model required

Open the repository in your assistant and send:

```text
Use EchoQuill with examples/team-review/meeting.srt.
Create concise English meeting minutes. Separate final decisions,
action items, deadlines, and unresolved questions.
Include source references for the key facts.
```

Compare the generated document with the [published English minutes](examples/team-review/notes/minutes.en.md). This sample already has subtitles, so it can be used in text-only mode.

### 3. Use your own material

Provide a recording or a transcript, and specify the intended document and reader. You can also supply an agenda, glossary, attendee list, or teaching materials to help resolve uncertain terms.

```text
Use EchoQuill to create meeting minutes from my recording.
Track changes to decisions, list action owners and deadlines,
and flag any important details that still need confirmation.
```

## Core Features

| Capability | What it does |
| :--- | :--- |
| Source preservation | Assigns source identifiers, keeps original wording, and retains audio/subtitle timestamps where available. |
| Local transcription | Uses faster-whisper; the default audio workflow uses a single multilingual `base` pass. |
| Fact-level review | Breaks draft items into reviewable facts, including responsibilities, dates, and decision states. |
| Evidence-gated rendering | Validates the review record and withholds items containing unresolved facts from the main document. |
| Decision tracking | Builds an ordered event history and calculates the current decision state from reviewed events. |
| Traceable corrections | Separates source text from corrections and records supporting evidence. |
| Reader-oriented documents | Produces meeting minutes, study notes, or management briefs, together with a source log. |

## Architecture

```mermaid
flowchart TD
    A[Audio or video] --> B[Local ASR]
    C[Subtitles or transcript] --> D[Source ledger]
    B --> D
    R[Reference materials] --> D
    B -. Optional .-> S[Speaker timeline]
    S --> D
    D --> E[Host assistant: structured draft]
    E -. Experimental .-> F[Task-driven audio review]
    F --> G[Fact-level review]
    D --> G
    E --> G
    G --> H[Evidence checks and publication gate]
    H --> I[Decision timeline and current state]
    H --> J[Notes or brief and source log]
    I --> J
    H -. Optional .-> K[(Project SQLite)]
```

The diagram describes the logical workflow, rather than a single automatic Python execution pipeline. The host assistant coordinates the scripts and performs semantic review.

### Three layers of reliability

**Perception:** preserve source text, timing and recognition uncertainty; optionally review critical audio or separate speaker turns.

**Semantics:** use the host assistant to judge each fact against the full source, including later corrections. Python validates the review record and its evidence before rendering. A narrow offline rule can also correct certain explicit Chinese draft/final-version submission errors. In v5.2, optional local NLI flags uncertain paraphrases for review. Explicit conflicts in supported budget and assignment formats can withhold a claim. The v5.1 release uses the earlier hard gate. [Model setup and limits](.agents/skills/echoquill/references/nli.md)

**Decisions:** associate related events with a decision identifier, order them by evidence position, and derive the latest supported state. A discussion does not become an approval merely because it appears near the end of a meeting.

See [SKILL.md](.agents/skills/echoquill/SKILL.md), the [editor specification](.agents/skills/echoquill/references/editor.md), and the [runtime guide](.agents/skills/echoquill/references/runtime.md).

## Optional Extensions

EchoQuill's default workflow does not require a project database, additional speech model, or speaker-separation model. Enable extra capabilities when the task justifies their cost.

### Critical audio review (experimental)

There are two optional approaches: explicitly request a second model during preparation, or select high-risk passages after drafting the document. Both retain original evidence and expose disagreements instead of assuming the new recognition result is correct.

The task-driven path defaults to a review budget of 5% of audio duration and 15% of initial transcription time. Passages exceeding the budget remain flagged. A second model may improve one passage while degrading another, especially in short mixed-language audio.

[Configuration and commands](.agents/skills/echoquill/references/runtime.md) · [Adaptive ASR examples](examples/adaptive-asr/) · [Comparison data](examples/asr-version-comparison/)

### Speaker diarization

Optional local ONNX models produce a speaker timeline. If you know the number of participants, provide it to the preparation script. Speaker labels remain anonymous until a user confirms the mapping for that recording.

Speaker identity, the person mentioned in a sentence, and the owner of a task must be treated separately.

[Runtime guide](.agents/skills/echoquill/references/runtime.md) · [Two-speaker test](examples/speakers/)

### Project memory (SQLite)

Archive reviewed meeting events into a local SQLite database when you need continuity between meetings. A standalone document does not require this step.

Ask questions such as:

- What tasks assigned last week still have no recorded outcome?
- Which decisions have been superseded, and where is the supporting evidence?
- What was the project's decision status as of a particular date?

A task without a progress report is `UNKNOWN`, not automatically overdue, incomplete, or completed. The database stores evidence references; original recordings and full source files remain separate.

[Project memory guide](.agents/skills/echoquill/references/memory.md) · [Three-meeting example](examples/project-memory/)

## Examples

| Example | Demonstrates |
| :--- | :--- |
| [Team review](examples/team-review/) | Pilot scope, an assigned checklist, and an unresolved amount. |
| [Budget timeline](examples/budget-timeline/) | Competing proposals and an approved budget with historical evidence. |
| [Scheduling brief](examples/主管简报/汇报简报.md) | Structured figures and context-supported terminology correction. |
| [Statistics notes](examples/课堂笔记示例/课堂笔记.md) | A worked example retained for learning. |
| [Project history](examples/project-memory/) | Task progress and decision changes across three fictional meetings. |

## Evaluation

[v1.54, v1.55 and v1.56: public meeting replay](benchmarks/public-meetings/v1.56.md)

[Real meeting records: unassisted host, v1.0, v5.0 and v5.2](benchmarks/public-meetings/)

[v5.2 temporal review and SQLite evaluation](benchmarks/verification/temporal-results.md)

[Frozen-draft comparison of six NLI policies](benchmarks/verification/policy-results.md)

[Four-arm factuality benchmark: unassisted host, v1.0, v5.0 and v5.1](benchmarks/verification/)

The repository publishes examples, raw timings, and known failure cases. These are targeted checks, not a comprehensive benchmark of real-world meeting accuracy.

### Speech recognition: accuracy and latency

| Test | Published observation |
| :--- | :--- |
| [90-second earnings call](examples/earnings-90s/) | 5.1% word error rate against the human reference. |
| [11-second archival speech](examples/jfk/) | 22 of 22 words matched after normalization. |

These measurements concern ASR, not the factual accuracy of generated documents.

The following runs processed the same 21.48-second Mandarin clip and 23.58-second bilingual clip on CPU, with three rounds per configuration:

| Configuration | Selected / rechecked per round | Median |
| :--- | :---: | ---: |
| v3.0 · automatic second model | 4 / 4 | 25.665 s |
| v3.1 · single pass | 0 / 0 | 5.350 s |
| v3.2 · task-driven screening | 3 / 0 | 5.350 s |

Timings include startup, model loading and file I/O. Host draft generation and human listening are excluded. The v3.2 run evaluated four fixed drafts; all selected passages exceeded the default audio budget. Its median therefore does **not** measure the cost of completed re-recognition.

The automatic second pass recovered the ordering of the pilot decision but produced a less informative reading of the bilingual budget statement. This is why the single-pass path remains the default.

[Raw timings](examples/asr-version-comparison/summary.csv) · [Candidate readings](examples/asr-version-comparison/evidence.csv)

### Other targeted checks

| Component | Observed result | Evidence |
| :--- | :--- | :--- |
| Fact review | Corrects a deliverable mix-up in an explicit submission instruction. | [Regression test](tests/test_verification.py) |
| Decision tracking | Resolves four budget events to the approved ¥90,000 outcome. | [Example](examples/budget-timeline/) |
| Speaker separation | Automatic counting merged two voices; a supplied count separated them into eight intervals, but missed a 0.65-second overlap. | [Test](examples/speakers/) |
| Project memory | Three assignments have distinct progress states; two decision changes retain old and new evidence. | [Example](examples/project-memory/) |

The factuality benchmark below the Evaluation heading covers short transcript tasks. Full-length meetings and scored free-form summaries remain future evaluation work.

## Developer Usage

Run from the repository root. The following command replays an existing source and reviewed example draft, without running a speech model:

```bash
python -X utf8 .agents/skills/echoquill/scripts/render.py examples/budget-timeline/source.json examples/budget-timeline/draft.json runs/budget
```

To start from a new transcript:

```bash
python -X utf8 .agents/skills/echoquill/scripts/prepare.py transcript.txt runs/my-meeting/source.json
```

The assistant creates a structured `draft.json`. From there, prepare a review form:

```bash
python -X utf8 .agents/skills/echoquill/scripts/verify.py source.json draft.json review.json
```

The assistant must complete the fact-level review before rendering; generating an empty review form does not verify the draft. Use the actual paths to your source and review files:

```bash
python -X utf8 .agents/skills/echoquill/scripts/render.py source.json review.json runs/my-meeting/notes
```

Use a fresh output directory when revising a document. Consult the [editor specification](.agents/skills/echoquill/references/editor.md) for draft and review schemas.

## Compatibility, Privacy & Limitations

- **Inputs:** TXT, Markdown, SRT, Whisper JSON with segments, and common media formats including WAV, MP3, M4A and FLAC.
- **Hosts:** the installer defaults to Codex; other assistants need support for local skills and Python script execution. TeleAgent desktop import remains unverified in hands-on testing.
- **Privacy:** audio transcription is local. The transcript and reference materials may be processed by the host assistant according to its own data policies. Local ASR does not imply an entirely offline workflow.
- **Accuracy:** evidence references and review gates reduce certain failure modes but do not guarantee factual correctness. Host semantic review, ASR, and diarization can all make mistakes. Check critical uncertain details against the original recording.
- **Memory:** project archiving is opt-in. Choose a suitable local storage location and manage access to the database and source files separately.

## Documentation

| Resource | Contents |
| :--- | :--- |
| [SKILL.md](.agents/skills/echoquill/SKILL.md) | Agent instructions and workflow |
| [Runtime guide](.agents/skills/echoquill/references/runtime.md) | Models, audio options and execution |
| [Editor specification](.agents/skills/echoquill/references/editor.md) | Document, decision and review formats |
| [Memory guide](.agents/skills/echoquill/references/memory.md) | Project archive and history queries |
| [Examples](examples/) | Sample input, drafts, notes and evaluation artifacts |
| [Tests](tests/) | Regression tests |
| [Version history](https://github.com/Pipedream-cell/EchoQuill/tags) | Tagged versions |

```text
EchoQuill/
├── .agents/skills/echoquill/   # Skill instructions, scripts and references
├── examples/                 # Demos and evaluation artifacts
├── tests/                    # Regression tests
├── dist/echoquill.zip         # Installable skill package
└── install.ps1 / install.sh / install.py
```

## Roadmap

Potential next steps, not claims of completed implementation:

- Evaluate the independent verifier on longer, naturally occurring meetings.
- Establish end-to-end baselines and test on longer, noisier and multilingual meetings.
- Improve task-driven review budgets and measure the accuracy/latency trade-off.
- Extend diarization evaluation to speaker-count errors and overlapping speech.

## Feedback

If you find an incorrect decision, a misattributed task, or an unsupported conclusion, please [open an issue](https://github.com/Pipedream-cell/EchoQuill/issues). Include a minimal shareable source, expected result, actual result, and environment details. Avoid posting confidential recordings or transcripts.

---

<div align="center">

**A useful note tells you what happened. A traceable note lets you check it.**

</div>
