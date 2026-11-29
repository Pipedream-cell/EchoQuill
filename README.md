# EchoQuill

[中文](#中文) · [English](#english) · [下载技能包 / Download the skill](https://raw.githubusercontent.com/Pipedream-cell/EchoQuill/main/dist/echoquill.zip)

## 中文

会开完了，大家还记得讨论过什么，却记不清最后定了什么、谁答应周五交第一版。把录音交给 EchoQuill，它会把决定、负责人和期限整理成一份纪要。想确认某一句？点开旁边的时间，就能找到对应的原话。

### 你想留下什么？

| 手头有什么 | EchoQuill 会帮你记下什么 |
|---|---|
| 一段会议录音 | 哪些事定了、接下来谁来做、哪些还得再谈。[看会议纪要](examples/录音纪要/会议纪要.md) |
| 一节课的逐字稿 | 核心概念、老师举的例子，以及课后该练什么。[看课堂笔记](examples/课堂笔记示例/课堂笔记.md) |
| 一场要汇报的讨论 | 给主管看的简报。比如 12 个班报名、首轮安排 8 个、剩下 4 个待确认，一张表就能说清楚。[看简报](examples/主管简报/汇报简报.md) |

录音听错了怎么办？在排班样例里，“云桥排班系统”被听成了“云桥排版系统”。议程里有全称，EchoQuill 就能改回来，并记下依据。同一场会里的追加预算听起来像“一万五”，也可能是“五万”。这笔钱会标为待核，方便你回听后再填。[看原话和勘误](examples/排班纪要/核对记录.md)

### 试一次

1. 在支持项目技能的 AI 助手里打开这个仓库，或将技能包解压到助手的本地技能目录，让 `echoquill` 文件夹里直接包含 `SKILL.md`。TeleAgent 的目录以桌面端为准，客户端导入仍待实测。[TeleAgent 使用说明](https://www.teleai.com.cn/doc/g4IDAN61hle8nzWWHUcy/G4gV2AU3BxuRZ0KUkOYn)
2. 附上录音、字幕或逐字稿。有议程、课件里的术语或参会名单，也可以一并提供。文字和字幕只需 Python 3.10+。处理录音还需安装 faster-whisper 和语音模型，语音识别在本机运行，整理工作由你使用的 AI 助手完成。[音频设置](.agents/skills/echoquill/references/runtime.md)
3. 告诉它写给谁、想看多细。想用仓库自带的样例，可以直接复制下面这句。

> 用 EchoQuill 把 `examples/排班讨论.srt` 整理成一份给教务主管看的简报。参考 `examples/议程.txt` 核对系统名称。数字放进表格，最后告诉我周五前谁要做什么。

你会拿到正文和一份单独的《核对记录》。有时间戳的来源可以按时间找，纯文本按段落找。仓库里的演示材料是模拟的，包括一段约 21 秒的普通话合成录音。[试听录音](examples/合成会议.wav)

## English

After a meeting, it’s easy to remember the discussion and forget who promised a first draft by Friday. Give EchoQuill the recording and it will pull out the decisions, owners, and deadlines. If a detail looks surprising, follow its timestamp to see exactly what was said.

### What would you like to keep?

| What you have | What you get |
|---|---|
| A meeting recording | Decisions, action items, and questions that still need an answer. [Read the minutes](examples/录音纪要/会议纪要.md) |
| A class transcript | Key ideas, the examples that explain them, and what to practice afterward. [Read the study notes](examples/课堂笔记示例/课堂笔记.md) |
| A discussion to report on | A short brief with figures in context. In the example, 12 classes signed up, 8 got a place in the first round, and 4 are waiting. [Read the brief](examples/主管简报/汇报简报.md) |

What if the transcript gets a word wrong? In the scheduling example, the recording software hears a word meaning “typesetting” in the system’s name. The agenda gives the correct name, which means “scheduling,” so EchoQuill corrects it and records the evidence. The proposed budget could be 15,000 or 50,000. That figure stays open for someone to check. [See the correction log](examples/排班纪要/核对记录.md)

### Give it a try

1. Open this repository in an AI assistant that supports project skills, or unpack the skill into your assistant’s local skills directory. The `echoquill` folder should contain `SKILL.md` directly. For TeleAgent, check the folder used by your desktop app. Import into the client still needs testing. [TeleAgent guide](https://www.teleai.com.cn/doc/g4IDAN61hle8nzWWHUcy/G4gV2AU3BxuRZ0KUkOYn)
2. Attach a recording, subtitles, or a transcript. An agenda, glossary, or list of names can help with corrections. Text and subtitles need Python 3.10+. Audio also needs faster-whisper and a speech model. Transcription runs locally, and your AI assistant writes the notes. [Audio setup](.agents/skills/echoquill/references/runtime.md)
3. Say who will read the result and how much detail they need. To try the included Chinese-language example, copy this prompt.

> Use EchoQuill to turn `examples/排班讨论.srt` into a short English brief for the head of academic affairs. Check the system name against `examples/议程.txt`, put the figures in a table, and tell me who owes what by Friday.

You get the finished notes and a separate record of the original wording and corrections. Recordings and subtitles have timestamps. Plain text has paragraph references. The examples use fictional material, including a 21-second synthesized Mandarin recording. [Listen to the sample](examples/合成会议.wav)

### 本地重放 / Replay the demo

准备好本地 base 模型后，在仓库根目录运行。命令使用样例自带的草稿，请选择一个新的输出目录。

With the base model available locally, run these commands from the repository root. They reuse the sample draft. Choose a fresh output directory for each run.

```powershell
$skill = '.agents/skills/echoquill'
python -X utf8 "$skill/scripts/prepare.py" examples/合成会议.wav runs/demo/source.json --offline --language zh
python -X utf8 "$skill/scripts/render.py" runs/demo/source.json examples/audio.draft.json runs/demo/notes --audio examples/合成会议.wav
python -X utf8 -m unittest discover -s tests
```
