# EchoQuill

把一份录音整理成参会者能执行的纪要、学生能复习的笔记，或主管能看懂的数字简报。正文保留结论与来源，另一份《核对记录》保存原转写、已勘误词和需回听的片段。

## 试用

[下载 EchoQuill 技能包](dist/echoquill.zip) · [查看会议纪要](examples/录音纪要/会议纪要.md) · [查看课堂笔记](examples/课堂笔记示例/课堂笔记.md) · [查看主管简报](examples/主管简报/汇报简报.md)

在支持项目技能的宿主中打开本目录，或把 `.agents/skills/echoquill` 作为本地技能安装。TeleAgent 可按桌面端实际的本地技能目录，将技能包解压为独立的 `echoquill` 文件夹，确保文件夹内直接包含 `SKILL.md`。本项目已运行 Python 链路，TeleAgent 客户端的安装与界面调用尚待联调。[TeleAgent 官方技能使用说明](https://www.teleai.com.cn/doc/g4IDAN61hle8nzWWHUcy/G4gV2AU3BxuRZ0KUkOYn)

以下示例假设工程位于 `D:\EchoQuill`。若下载到其他目录，把示例中的路径替换为实际位置：

> 使用 D:\EchoQuill\.agents\skills\echoquill\SKILL.md，把 D:\EchoQuill\examples\合成会议.wav 整理成标准会议纪要。列出已定事项、行动负责人和期限，把待定的内容单列。成品放在 D:\EchoQuill\runs\我的第一次纪要。

要体验勘误和不同读者的输出，可以换成：

> 用 EchoQuill 阅读 examples/排班讨论.srt，参照 examples/议程.txt 校对系统名称。给教务主管一份简短汇报，能核实的数字用表格呈现，有歧义的金额保留原话。

## 工程结构

| 位置 | 用途 |
|---|---|
| `.agents/skills/echoquill/SKILL.md` | 宿主智能体的入口，定义何时复核、怎样取舍、如何交付 |
| `scripts/prepare.py`（在技能内） | 通过 faster-whisper 识别录音，或导入已有字幕/文字，提取可引用的片段 |
| `references/editor.md`（在技能内） | 三种文档的写作规则、详略档和带证据的草稿格式 |
| `scripts/render.py`（在技能内） | 校验原句、勘误依据与片段号，生成 Markdown 主文和核对记录 |
| `examples/` | 中文合成录音、构造的教学/排班材料，以及各模式准备好的成品与草稿 |
| `.models/faster-whisper-base/` | 本机的离线语音识别模型，单独存储 |
| `dist/echoquill.zip` | 可分发的 Skill，包含提示词、参考说明和运行脚本 |

实际文稿由宿主语言模型根据本次输入撰写。输入可从音频或现成文本开始。Python 负责转写、校验和排版；自定义模型密钥并非项目必需。中文 ASR 的原文可能含繁体，正文可以使用简体，证据引文保持原样。没有说话人标注的录音依靠明确的自报身份或称呼来分配责任。

## 开发者重放

从仓库根目录运行，使用一个新的输出路径。下面重放样例附带的编辑草稿；处理全新录音时，由宿主阅读新底稿撰写新的草稿。

```powershell
$skill = '.agents/skills/echoquill'
python -X utf8 "$skill/scripts/prepare.py" examples/合成会议.wav runs/第一次/source.json --offline --language zh
python -X utf8 "$skill/scripts/render.py" runs/第一次/source.json examples/audio.draft.json runs/第一次/成品 --audio examples/合成会议.wav
python -X utf8 -m unittest discover -s tests
```

本机验证使用 Python 3.14、faster-whisper 1.2.1 和多语种 base。其他机器使用文本路径只需 Python 3.10+。转写音频先按技能内 `references/runtime.md` 安装依赖和准备权重。模型快照为 `ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66`，模型文件下载时已按发布方 SHA-256 核验。语音引擎与模型独立于技能包。[faster-whisper](https://github.com/SYSTRAN/faster-whisper/tree/v1.2.1) · [模型来源](https://huggingface.co/Systran/faster-whisper-base/tree/ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66)

## 已验证的样例

- 约 21 秒的普通话合成录音，用于测试离线转写、否定/提议、负责人、期限和回听链接。成品在 `examples/录音纪要`。
- 排班讨论和议程用于测试术语勘误、两种金额读法及不同数据口径。相同底稿分别生成 `examples/排班纪要` 和 `examples/主管简报`。
- 文字课堂片段用于测试在缺少时间戳时依段落引用，以及定义、反例和作业的取舍。成品在 `examples/课堂笔记示例`。

这些材料均为演示用构造样例。真实会议，特别是多人抢话或远场嘈杂录音，仍需要用原声验证结果。
