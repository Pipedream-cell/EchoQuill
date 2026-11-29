# EchoQuill · 把录音整理成笔记

**开完会，记得谁要在周五交什么。下了课，找得到老师举过的那个例子。**
**Leave a meeting knowing who owes what by Friday. Leave class with the example that made the idea click.**

[下载技能包 / Download the skill](https://raw.githubusercontent.com/Pipedream-cell/EchoQuill/main/dist/echoquill.zip) · [安装 / Install](#install) · [使用 / Usage](#usage)

---

## TL;DR

把录音、字幕或逐字稿交给 EchoQuill，告诉它写给谁看。你会得到一份会议纪要、课堂笔记或汇报简报，以及一份可以逐条核对的原话记录。

Give EchoQuill a recording, subtitles, or a transcript and tell it who will read the result. You get meeting minutes, study notes, or a short brief, plus a separate record of the original wording.

```text
录音 Audio → 本地转写 Local transcription ─┐
字幕或文字 Subtitles or text ──────────────┴→ AI 助手整理 Assistant edits → 正文 Notes + 核对记录 Source log
```

## 它是怎么工作的 · How it works

1. **记下原话 / Capture.** faster-whisper 在本机识别录音并保留时间。已有字幕或文字可以直接用。Audio is transcribed locally with timestamps. Existing text goes straight to editing.
2. **核对疑点 / Check.** 助手用上下文、议程和术语表核对名字与数字，查不清的标出来。Your assistant checks doubtful wording against the transcript and any references you supply. Unresolved details stay flagged.
3. **按读者取舍 / Edit.** 会议保留决定与分工，课堂保留概念与例子，简报保留数字及其口径。Minutes track decisions and owners, study notes keep explanations and examples, and briefs explain what each number measures.

## 实测样例 · See the results

| 场景 / Input | 成品里能看到什么 / What to look for |
|---|---|
| [21 秒普通话合成录音 / 21-second Mandarin demo](examples/合成会议.wav) | 一号楼试点已定，二号楼还要等。Building 1 is confirmed, while Building 2 is pending. [会议纪要 / Minutes](examples/录音纪要/会议纪要.md) |
| 排班会 / Scheduling meeting | 12 个班报名、8 个入选、4 个待定。12 classes signed up, 8 got places, and 4 are waiting. [简报 / Brief](examples/主管简报/汇报简报.md) |
| 统计课 / Statistics class | 用候车时间讲中位数，留下反例和课后练习。A waiting-time example explains the median and leads into a practice question. [课堂笔记 / Study notes](examples/课堂笔记示例/课堂笔记.md) |

在排班样例里，议程能证明“排版系统”应为“排班系统”。但追加预算既可能是“一万五”，也可能是“五万”，所以金额留待核实。The agenda settles a misheard system name. It cannot settle whether the budget was 15,000 or 50,000, so the brief flags it for review. [核对记录 / Source log](examples/主管简报/核对记录.md)

<a id="install"></a>

## 安装 · Installation

准备 Python 3.10+ 和支持本地 Skill 的 AI 助手。安装命令从仓库根目录运行。音频依赖装到运行脚本的 Python 环境，可以先激活虚拟环境。
Start with Python 3.10+ and an assistant that supports local skills. Run the installer from the checkout. It installs audio dependencies into the selected Python environment, so activate your preferred virtual environment first.

```sh
git clone https://github.com/Pipedream-cell/EchoQuill.git
cd EchoQuill
```

**Windows / PowerShell**

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

**macOS / Linux**

```sh
sh install.sh
```

- **安装位置 / Destination.** 默认安装到 `~/.codex/skills/echoquill`，支持 `CODEX_HOME`。其他助手可指定技能父目录，如 Windows 的 `-SkillsDir "D:\MyAssistant\skills"` 或 macOS/Linux 的 `--skills-dir "/path/to/skills"`。The installer adds an `echoquill` folder to the chosen skills directory and checks it by generating sample study notes.
- **仅处理文字 / Text only.** Windows 加 `-TextOnly`，macOS/Linux 加 `--text-only`。This skips the speech dependency and still supports TXT, Markdown, SRT, and Whisper JSON.
- **首次转写 / First recording.** 默认首次处理音频时下载多语种 base 模型。已有本地模型可设置 `ECHOQUILL_MODEL` 为模型目录。The default speech model downloads on first use. Set `ECHOQUILL_MODEL` to an existing local model folder to reuse it. [音频设置 / Audio setup](.agents/skills/echoquill/references/runtime.md)
- **手动安装 / Manual install.** 将技能包解压到助手的技能目录，确保 `echoquill/SKILL.md` 直接存在。在助手使用的 Python 中运行 `python -m pip install faster-whisper==1.2.1` 即可配置转写依赖。Unzip the skill into your assistant’s skills directory and install the speech dependency in the Python environment your assistant uses. For TeleAgent, use its desktop skills directory. [TeleAgent 指南 / Guide](https://www.teleai.com.cn/doc/g4IDAN61hle8nzWWHUcy/G4gV2AU3BxuRZ0KUkOYn)

<a id="usage"></a>

## 使用 · Usage

在助手里打开本仓库，开启新对话，复制下面的一句。换成自己的材料时，附上文件或给出完整路径。
Open the checkout in your assistant, start a new chat, and try either prompt. For your own material, attach the file or give its full path.

> 用 EchoQuill 把 `examples/合成会议.wav` 整理成会议纪要。把已定的事情和还在讨论的事情分开，列出谁负责、什么时候交。

> Use EchoQuill to turn `examples/排班讨论.srt` into a short English brief. Check the system name against `examples/议程.txt`, put the figures in a table, and tell me who owes what by Friday.

需要复习时，可以说“保留一个例子和老师留的作业”。赶时间时，可以说“只保留决定和下一步”。For study notes, ask for one worked example and the homework. For a quick read, ask for decisions and next steps only.

### 命令行重放示例 · Replay the sample

从仓库根目录运行，选择新的输出目录。下面用随库字幕和编辑草稿复现主管简报。处理自己的材料时，由助手根据新底稿撰写草稿。
Run from the repository root with a fresh output directory. These commands replay the included brief using its subtitles and prepared draft. For new recordings, the assistant writes a new draft from the transcript.

```sh
python -X utf8 .agents/skills/echoquill/scripts/prepare.py examples/排班讨论.srt runs/demo/source.json --reference examples/议程.txt
python -X utf8 .agents/skills/echoquill/scripts/render.py runs/demo/source.json examples/brief.draft.json runs/demo/notes
```

```text
runs/demo/notes/
├── 汇报简报.md   Brief with figures and next steps
└── 核对记录.md   Original wording and corrections
```

## 使用边界 · What to expect

语音识别在本机完成。转写稿由你选择的 AI 助手整理，文本在哪里处理取决于助手配置。多人抢话时可能漏字，涉及金额、人名和期限的疑点值得回听。仓库中的例子是模拟材料，TeleAgent 桌面端导入仍待实测。

Speech recognition runs on your machine. Where the transcript is processed depends on your AI assistant. Overlapping voices can cause omissions, so check flagged amounts, names, and deadlines against the recording. The examples use fictional material. TeleAgent desktop import still needs hands-on testing.

## 目录结构 · Project layout

```text
EchoQuill/
├── install.ps1 / install.sh / install.py     安装入口 / Installers
├── .agents/skills/echoquill/                技能、写作指南和脚本 / Skill, guides and scripts
├── examples/                                录音、字幕、草稿与成品 / Inputs, drafts and notes
├── tests/                                   回归测试 / Regression tests
└── dist/echoquill.zip                       可分发技能包 / Skill download
```
