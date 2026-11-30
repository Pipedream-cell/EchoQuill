# EchoQuill

**Leave a meeting knowing who owes what by Friday. Leave class with the example that made the idea click.**

[Download the skill](https://raw.githubusercontent.com/Pipedream-cell/EchoQuill/v5.0/dist/echoquill.zip) · [Install](#install) · [Usage](#usage)

---

## What EchoQuill does

Give EchoQuill a recording, subtitles, or a transcript and tell it who will read the result. You get meeting minutes, study notes, or a short brief. Each key point links back to the original wording so you can check what was said.

```text
Audio → Local transcription ─┐
Subtitles or plain text ─────┴→ Your AI assistant → Notes and source log
```

## A note you can check

> **Decision:** Start the pilot in Building 1 only. Opening both buildings on Monday was an earlier proposal.
>
> **Action:** Alex will send the checklist by Friday.
>
> **Still open:** The budget could be 15,000 or 50,000. Finance needs to confirm it.

These are the results from the [two-voice demo](examples/team-review/team-review.wav). Follow the timestamps in the [English minutes](examples/team-review/notes/minutes.en.md) to see exactly where each detail came from. In a separate scheduling example, the agenda confirms that a term transcribed as “typesetting system” should read “scheduling system.” [See the correction and its evidence](examples/%E4%B8%BB%E7%AE%A1%E7%AE%80%E6%8A%A5/%E6%A0%B8%E5%AF%B9%E8%AE%B0%E5%BD%95.md#S0004)

## What changed in each release

| Release | What changed from the previous version | Result on the published example |
|---|---|---|
| [v1.0](https://github.com/Pipedream-cell/EchoQuill/compare/c30dcb3...v1.0) | Earlier versions checked that a quotation existed. v1.0 also checks what it supports about each action. | The Friday hand-in test checks three fields. The owner and deadline are supported; the deliverable changes from “final version” to “first draft.” [Verification test](tests/test_verification.py) |
| [v2.0](https://github.com/Pipedream-cell/EchoQuill/compare/v1.0...v2.0) | Decision timelines preserve proposals and revisions alongside the final outcome. | Four budget remarks produce one approved amount, ¥90,000. The earlier ¥100,000 and ¥80,000 figures remain in the timeline. [Budget example](examples/budget-timeline/) |
| [v3.0](https://github.com/Pipedream-cell/EchoQuill/compare/v2.0...v3.0) | A second speech model automatically rechecks uncertain passages and saves both readings. | It rechecked four passages per round. It recovered “first” in the Building 1 pilot decision, but heard a bilingual budget remark as “No, no, no, no.” [Passage comparisons](examples/asr-version-comparison/evidence.csv) |
| [v3.1](https://github.com/Pipedream-cell/EchoQuill/compare/v3.0...v3.1) | A single base-model pass became the default again. Word timestamps and confidence scores stayed available, with a second pass on request. | On the same two clips, default processing time fell from 25.67 s to 5.35 s (median). The first-pass text was identical. [Timing data](examples/asr-version-comparison/summary.csv) |
| [v3.2](https://github.com/Pipedream-cell/EchoQuill/compare/v3.1...v3.2) | Optional review uses the draft to choose passages where a recognition error could change the answer. | Four draft tasks selected three passages per round, compared with zero on the v3.1 default. All three exceeded the audio budget and were flagged for listening. [Selected passages](examples/asr-version-comparison/evidence.csv) |
| [v4.0](https://github.com/Pipedream-cell/EchoQuill/compare/v3.2...v4.0) | An optional speaker timeline shows who spoke when, using anonymous labels until a user confirms names. | On a 23.58 s two-voice clip, automatic counting found one speaker. Supplying the known count found two speakers across eight intervals. The first 0.65 s overlap was missed. [Speaker test](examples/speakers/) |
| [v5.0](https://github.com/Pipedream-cell/EchoQuill/compare/v4.0...v5.0) | A local project database links tasks and decision changes across meetings. | Across three fictional meetings, three assignments ended in three distinct states: completed, in progress, and unknown. Two decision changes link back to both the old and new evidence. [Project history](examples/project-memory/) |

### Speech recognition timing on the same recordings

Each round processed a 21.48 s Mandarin clip and a 23.58 s bilingual clip on the same CPU. Times include startup, model loading, and file I/O. The v3.2 run also evaluated four fixed drafts. Draft writing and human listening time are excluded.

| Configuration | Passages selected / rechecked per round | Round 1 | Round 2 | Round 3 | Median |
|---|---:|---:|---:|---:|---:|
| v3.0, automatic second pass | 4 / 4 | 28.385 s | 24.912 s | 25.665 s | 25.665 s |
| v3.1, default single pass | 0 / 0 | 6.508 s | 5.350 s | 5.154 s | 5.350 s |
| v3.2, task-driven review enabled | 3 / 0 | 6.019 s | 5.350 s | 5.313 s | 5.350 s |

On these short clips, every passage selected by v3.2 exceeded its default limit of 5% of recording length. The equal medians therefore compare the cost of screening passages with the single-pass baseline. They do not measure how long a completed v3.2 second pass takes. [Raw timings](examples/asr-version-comparison/summary.csv) · [Candidate readings](examples/asr-version-comparison/evidence.csv)

## Try it with subtitles first

Open this checkout in an assistant that supports project skills, or install EchoQuill using the [text-only option](#install). Copy this prompt into a new chat. The sample subtitles are already transcribed, so this route needs no speech model.

> Use EchoQuill on `examples/team-review/meeting.srt`. Write short English minutes. Tell me what was finally approved, who has a deadline, and which budget figure still needs checking. Link each item to its source.

Compare your result with the [English sample](examples/team-review/notes/minutes.en.md). To see how the speech recognizer handled an interruption, read the [recording test notes](examples/team-review/README.md).

## How it works

1. **Capture the original wording.** EchoQuill uses faster-whisper to transcribe audio locally and keep timestamps. Existing subtitles and text go straight to editing.
2. **Check doubtful details.** Your assistant can use an agenda, glossary, or attendee list to check names and terms. The source log records each correction and flags details that still need a second listen.
3. **Write for the reader.** Meeting minutes track decisions, owners, and deadlines. Study notes keep explanations and examples. Briefs put figures in context.

## See the results

On a continuous 90-second recording of a real earnings call, EchoQuill produced 24 segments with 5.1% word error rate against the human reference. [90-second meeting test and correction](examples/earnings-90s/README.md)

On an 11-second archival excerpt from Kennedy’s inaugural address, all 22 words matched the official transcript after normalization. [Historical audio test and sources](examples/jfk/README.md)

The samples below use fictional meetings and lessons in Mandarin.

| Sample | What to look for |
|---|---|
| [21-second meeting recording](examples/%E5%90%88%E6%88%90%E4%BC%9A%E8%AE%AE.wav) | Building 1 is confirmed for the pilot. Building 2 is still pending. [Read the minutes](examples/%E5%BD%95%E9%9F%B3%E7%BA%AA%E8%A6%81/%E4%BC%9A%E8%AE%AE%E7%BA%AA%E8%A6%81.md) |
| Scheduling meeting | Twelve classes signed up, eight got places, and four are waiting. [Read the brief](examples/%E4%B8%BB%E7%AE%A1%E7%AE%80%E6%8A%A5/%E6%B1%87%E6%8A%A5%E7%AE%80%E6%8A%A5.md) |
| Statistics class | A waiting-time example explains the median and leads into a practice question. [Read the study notes](examples/%E8%AF%BE%E5%A0%82%E7%AC%94%E8%AE%B0%E7%A4%BA%E4%BE%8B/%E8%AF%BE%E5%A0%82%E7%AC%94%E8%AE%B0.md) |

In the scheduling meeting, the agenda confirms that a misheard name refers to the scheduling system. The proposed budget could be 15,000 or 50,000, so the brief leaves the amount open. [See the source log](examples/%E4%B8%BB%E7%AE%A1%E7%AE%80%E6%8A%A5/%E6%A0%B8%E5%AF%B9%E8%AE%B0%E5%BD%95.md)

## Install

Start with Python 3.10 or later and an AI assistant that supports local skills. Activate your preferred Python environment, then clone the repository.

```sh
git clone https://github.com/Pipedream-cell/EchoQuill.git
cd EchoQuill
```

**Windows (PowerShell)**

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

**macOS or Linux**

```sh
sh install.sh
```

The installer copies the skill to `~/.codex/skills/echoquill` by default, respects `CODEX_HOME`, and generates sample study notes as a quick check.

- **Another assistant:** Pass `-SkillsDir "D:\MyAssistant\skills"` on Windows or `--skills-dir "/path/to/skills"` on macOS or Linux.
- **Text only:** Add `-TextOnly` on Windows or `--text-only` on macOS or Linux to skip the speech dependency. TXT, Markdown, SRT, and Whisper JSON still work.
- **Your first recording:** The multilingual base model downloads on first use. Set `ECHOQUILL_MODEL` to an existing local model folder to reuse it.
- **Manual installation:** Unzip the skill into your assistant's skills directory so it contains `echoquill/SKILL.md`. For audio, run `python -m pip install faster-whisper==1.2.1 av==15.1.0` in the Python environment your assistant uses. For TeleAgent, use its desktop skills directory. [TeleAgent guide](https://www.teleai.com.cn/doc/g4IDAN61hle8nzWWHUcy/G4gV2AU3BxuRZ0KUkOYn)

## Usage

Open this repository in your assistant, start a new chat, and try either prompt. For your own material, attach the file or give its full path.

> Use EchoQuill to turn the sample WAV recording in the examples folder into English meeting minutes. List what was decided, who owns each action, when it is due, and what is still open.

> Use EchoQuill to turn the sample scheduling subtitles into a short English brief. Check the system name against the agenda in the same folder, put the figures in a table, and tell me who owes what by Friday.

For study notes, ask for one worked example and the homework. For a quick read, ask for decisions and next steps only.

### Replay the sample from the command line

Run this from the repository root. It uses the included transcript and draft to generate the sample brief and its source log in a fresh output directory.

```sh
python -X utf8 .agents/skills/echoquill/scripts/render.py examples/schedule.source.json examples/brief.draft.json runs/demo/notes
```

To start with your own transcript, save it as `transcript.txt` and run the following command. Give the resulting file to your assistant and ask EchoQuill to write the notes.

```sh
python -X utf8 .agents/skills/echoquill/scripts/prepare.py transcript.txt runs/my-meeting/source.json
```

## Recheck critical speech

Audio preparation keeps word timestamps and confidence from the first pass. The default runs the base model once. For a single pass with small, use `--model small`. Optional local re-recognition requires an explicit `--second-model` or `ECHOQUILL_SECOND_MODEL`. This experimental mode can add latency and lose meaning on short multilingual clips. Its audio budget defaults to 90 seconds. Use `--no-second-pass` to override an environment setting. The transcript retains both readings and the notes link disagreements to their source. [Two recordings and observed differences](examples/adaptive-asr/README.md)

### Task-driven audio review (experimental)

Start audio preparation with `--task-ready`. After writing the requested document draft, run `python .agents/skills/echoquill/scripts/task_asr.py meeting.wav source.json draft.json task-source.json`. Use the resulting ledger for verification and rendering. Only cited facts with sufficient task importance and recognition risk qualify. Default budgets are 5% of recording duration and 15% of first-pass time. The source log retains skipped or disputed evidence. [Usage and budget details](.agents/skills/echoquill/references/runtime.md)

## Identify speaker turns

For multi-speaker recordings, add `--diarize segmentation.onnx embedding.onnx` to audio preparation. Supply `--num-speakers 2` when the number is known. The source log includes anonymous speaker turns and times, including speech absent from the transcript. After the user identifies a voice, save a confirmed name with `speakers.py`. [Local models and commands](.agents/skills/echoquill/references/runtime.md#%E8%AF%B4%E8%AF%9D%E4%BA%BA%E5%88%86%E7%A6%BB%E4%B8%8E%E5%A7%93%E5%90%8D%E7%A1%AE%E8%AE%A4) · [Two-voice recording and measured results](examples/speakers/README.md)

## Track a project across meetings

Archive reviewed meetings into a project-local SQLite file. Query assignments by owner and assignment date, see their status as of a chosen date, or retrieve the evidence on both sides of a revoked or superseded decision. A task with no progress report has status UNKNOWN. [Three-meeting example](examples/project-memory/README.md) · [Input fields and commands](.agents/skills/echoquill/references/memory.md)

## Follow a meeting decision

The [budget example](examples/budget-timeline/budget.srt) follows a proposal of ¥100,000, a revision to ¥80,000, a competing minimum of ¥90,000 and the final approval. The [minutes](examples/budget-timeline/notes/%E4%BC%9A%E8%AE%AE%E7%BA%AA%E8%A6%81.md) show the approved amount. The [timeline](examples/budget-timeline/notes/%E6%A0%B8%E5%AF%B9%E8%AE%B0%E5%BD%95.md#timeline-D1) preserves all four remarks with timestamps. Replay the reviewed draft from the repository root:

```sh
python -X utf8 .agents/skills/echoquill/scripts/render.py examples/budget-timeline/source.json examples/budget-timeline/draft.json runs/budget
```

## Verify a new draft

Run `python -X utf8 .agents/skills/echoquill/scripts/verify.py source.json draft.json review.json`. Ask the host assistant to review each fact against the full transcript, including subsequent corrections, and record its verdict, evidence IDs and reasoning in the generated form. Then pass `review.json` as the draft to `render.py`. The source log shows each judgment. An unresolved fact withholds the whole item. Older drafts take the same review path.

The offline rule for an explicit Chinese submission instruction can correct a draft/final-version mix-up directly. Other wording relies on the host's semantic review. No additional model API is required.

## What to expect

Speech recognition runs on your machine. Where the transcript is processed depends on your AI assistant. Overlapping voices can cause omissions, so check flagged amounts, names, and deadlines against the recording. TeleAgent desktop import still needs hands-on testing.

## Project layout

```text
EchoQuill/
├── install.ps1 / install.sh / install.py    Installers
├── .agents/skills/echoquill/                Skill, writing guides, and scripts
├── examples/                                Inputs, drafts, and finished notes
├── tests/                                   Regression tests
└── dist/echoquill.zip                       Packaged skill
```
