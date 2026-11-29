# EchoQuill

**Leave a meeting knowing who owes what by Friday. Leave class with the example that made the idea click.**

[Download the skill](https://raw.githubusercontent.com/Pipedream-cell/EchoQuill/v5.0/dist/echoquill.zip) · [Install](#install) · [Usage](#usage)

---

## 版本演进

当前快照 **v5.0 · 跨会议记忆与任务追踪**。各标签保留对应源码与可安装的 Skill 包。

| 版本 | 改动方向 | 相对上一版的变化 | 样例表现与限制 |
|---|---|---|---|
| [v1.0](https://github.com/Pipedream-cell/EchoQuill/tree/v1.0) | 逐事实验证 | 原版只核对引文位置。本版分别复核结论、负责人、期限等字段，记录四类判定，暂缓发布未通过的条目。 [代码对比](https://github.com/Pipedream-cell/EchoQuill/compare/c30dcb3e4bfafd2146f1200f5cd0be25c85778aa...v1.0) | “周五交最终版本”在明确指令样例中可纠正为“周五交初稿”。自由表述仍依赖宿主审阅。 |
| [v2.0](https://github.com/Pipedream-cell/EchoQuill/tree/v2.0) | 决策状态与时间线 | 在 v1.0 的事实复核上增加决策事件，按原文位置重放提议、分歧、批准、撤回和取代。 [代码对比](https://github.com/Pipedream-cell/EchoQuill/compare/v1.0...v2.0) | 预算样例只在现状中显示获批的 9 万元，先前的 10 万元提议和 8 万元建议保留在时间线。 |
| [v3.0](https://github.com/Pipedream-cell/EchoQuill/tree/v3.0) | 自动双模型复识 | 从 v2.0 的单次转写改为保存逐词概率和时间，遇到不确定的关键内容时自动用 small 局部复识。 [代码对比](https://github.com/Pipedream-cell/EchoQuill/compare/v2.0...v3.0) | 中文样例找回“先在一号楼试点”的“先”；双语样例中的预算主体可能丢失。底稿保留两种读法。 |
| [v3.1](https://github.com/Pipedream-cell/EchoQuill/tree/v3.1) | 恢复单次 base 默认路径 | 相对 v3.0，默认只跑一次 base，保留逐词证据，双模型复识改为显式启用。 [代码对比](https://github.com/Pipedream-cell/EchoQuill/compare/v3.0...v3.1) | 默认无需加载 small。普通会议可以直接生成底稿，需要比较候选读法时再启用复识。 |
| [v3.2](https://github.com/Pipedream-cell/EchoQuill/tree/v3.2) | 任务驱动复识 | 沿用 v3.1 的默认路径。可选流程在生成草稿后，按事实重要性和识别风险选择证据窗口，同时限制音频长度和额外时间。 [代码对比](https://github.com/Pipedream-cell/EchoQuill/compare/v3.1...v3.2) | 同一双语录音中，预算任务标出中文否定片段，清单任务没有触发。短录音中目标窗口可能超过预算。 |
| [v4.0](https://github.com/Pipedream-cell/EchoQuill/tree/v4.0) | 说话人分离 | 在 v3.2 上加入可选的本地发言时间线。段和词可标注匿名编号、换人、重叠或归属不明，姓名由用户确认。 [代码对比](https://github.com/Pipedream-cell/EchoQuill/compare/v3.2...v4.0) | 23.58 秒双人样例在给定人数时分出 2 人、8 个区间；自动估计只分出 1 人，首次打断的 0.65 秒重叠漏检。 |
| [v5.0](https://github.com/Pipedream-cell/EchoQuill/tree/v5.0) | 跨会议记忆与任务追踪 | 从单场纪要扩展到项目级 SQLite 历史，保存已复核的任务、进度、决策变更及其引文。 [代码对比](https://github.com/Pipedream-cell/EchoQuill/compare/v4.0...v5.0) | 三场模拟会议中可以区分任务已完成、进行中和进度未知，也能回查 8 万元预算取代 10 万元预算的两次会议证据。 |

### v3.0、v3.1 与 v3.2 实测

同一台 CPU，使用一段 21.48 秒中文会议和一段 23.58 秒双语会议，配四份固定任务草稿。每个版本跑三轮。表中耗时为每轮处理两段录音的总耗时中位数，包含命令启动、模型加载和底稿读写；v3.2 还包含四次任务筛选。宿主写草稿和人工回听耗时另计。

| 运行方式 | 每轮进入预算判断 | 每轮实际重听 | 耗时中位数 |
|---|---:|---:|---:|
| v3.0 自动双模型 | 4 段 | 4 段 | 25.67 秒 |
| v3.1 单次 base | 0 段 | 0 段 | 5.35 秒 |
| v3.2 开启任务驱动，使用默认预算 | 3 段 | 0 段 | 5.35 秒 |

三版的首轮文本相同。v3.0 的候选恢复了“先在一号楼试点”，也把一处预算待确认听成“No, no, no, no.”。v3.2 的三个目标窗口均超过录音时长 5% 的上限，留下回听提示。两份短录音只能说明这些样例的耗时与选段表现。[逐轮数据](examples/asr-version-comparison/summary.csv) · [各段原文与候选](examples/asr-version-comparison/evidence.csv)

## TL;DR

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

For multi-speaker recordings, add `--diarize segmentation.onnx embedding.onnx` to audio preparation. Supply `--num-speakers 2` when the number is known. The source log includes anonymous speaker turns and times, including speech absent from the transcript. After the user identifies a voice, save a confirmed name with `speakers.py`. [Local models and commands](.agents/skills/echoquill/references/runtime.md#说话人分离与姓名确认) · [Two-voice recording and measured results](examples/speakers/README.md)

## Track a project across meetings

Archive reviewed meetings into a project-local SQLite file. Query assignments by owner and assignment date, see their status as of a chosen date, or retrieve the evidence on both sides of a revoked or superseded decision. A task with no progress report has status UNKNOWN. [Three-meeting example](examples/project-memory/README.md) · [Input fields and commands](.agents/skills/echoquill/references/memory.md)

## Follow a meeting decision

The [budget example](examples/budget-timeline/budget.srt) follows a proposal of ¥100,000, a revision to ¥80,000, a competing minimum of ¥90,000 and the final approval. The [minutes](examples/budget-timeline/notes/会议纪要.md) show the approved amount. The [timeline](examples/budget-timeline/notes/核对记录.md#timeline-D1) preserves all four remarks with timestamps. Replay the reviewed draft from the repository root:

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
