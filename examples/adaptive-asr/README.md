# 局部二次识别实测

本例显式开启可选的双模型实验。默认路径只运行首轮。使用仓库已有的两份 WAV，CPU int8，faster-whisper 1.2.1、PyAV 15.1.0。首轮为多语种 base，次轮为多语种 small。表中时长为实际送入 small 的音频长度。

| 录音 | 选择 | 复识结果 |
|---|---|---|
| [中文合成会议](../合成会议.wav)，21.48 秒 | 5 段中选中 3 段，共 10.58 秒 | S0001 两次一致。S0003 从“今天決定現在1號樓試點”变为“今天決定先在1號樓試點”，后者与仓库已有示例一致。S0004 出现标点及“週／周”差异。 |
| [双语会议](../team-review/team-review.wav)，23.58 秒 | 7 段中选中 1 段，共 0.72 秒 | S0005 的首轮为“Yusuan還沒有確認.”，英文语言设置下次轮为“No, no, no, no.”。样例说明此处是中文的预算待确认，次轮遗漏预算含义，应回听。 |

[中文逐词底稿](source.json) · [双语逐词底稿](team-review.source.json) · [双语录音说明](../team-review/README.md)

从仓库根目录复现。已缓存模型可加 --offline，或把两个模型参数换成本地目录。

```sh
python .agents/skills/echoquill/scripts/prepare.py examples/合成会议.wav runs/zh.json --model base --second-model small --language zh --term 試點
python .agents/skills/echoquill/scripts/prepare.py examples/team-review/team-review.wav runs/team.json --model base --second-model small --language en
```
