# 运行与交付

文字、SRT 和 Whisper JSON 路径只用 Python 3.10+ 标准库。使用脚本所在的 Python 安装音频依赖：

```powershell
python -m pip install "faster-whisper==1.2.1" "av==15.1.0"
```

默认用 CPU int8 和多语种 base。代码仓库若带有本地 `.models/faster-whisper-base` 会优先使用；也可指定 `--model "模型目录"` 或环境变量 `ECHOQUILL_MODEL`。首次按模型名称运行会下载权重；已有完整模型时可加 `--offline`。本地 ASR 无需 API 密钥。文稿整理使用当前智能体的语言模型，所选宿主决定文本处理位置。

音频默认按时间切段，不识别发言人身份。单声道多人重叠或远场杂音可能造成漏字。时间戳来自识别器，只用作定位。给了字幕或手工转写时可以跳过 ASR。提供参考资料前，先把相关原文提取成文本，保留资料名称；不要为了纠错而自行虚构一份词表。

若需回听位置，渲染时传入原录音路径。相对路径保存在核对记录中；支持媒体片段链接的播放器能定位到对应秒数，其他播放器按标出的时间拖动。原来源与两个 Markdown 文档的相对位置应保留。

[转写引擎及许可证](https://github.com/SYSTRAN/faster-whisper/tree/v1.2.1) · [多语种 base 权重](https://huggingface.co/Systran/faster-whisper-base) · [NotebookLM 关于基于来源的笔记和报告](https://support.google.com/notebooklm/answer/16206563)


## 局部二次识别

默认运行 base 首轮转写，保存每个识别词的 word、start、end 和 probability。低于 0.55 的词前后三个词内若出现数字或金额、日期、否定、姓名线索或指定术语，整段进入候选。按最低相关词概率优先，选取能放进剩余预算的片段，默认最多再识别 90 秒音频。该数值指送入模型的音频长度，实际计算耗时取决于设备。

```sh
python -X utf8 scripts/prepare.py meeting.wav source.json --language zh --second-model small --second-pass-seconds 45 --term 王明 --term 排班系统
```

候选出现时才加载复识模型。默认 tiny → base、base → small、small → medium、medium → large-v3；自定义目录无法推断等级时，请用 `--second-model` 或 `ECHOQUILL_SECOND_MODEL` 指定更强模型的名称或本地目录。两个模型共用 `--offline` 设置。可用 `--no-second-pass` 单独运行首轮。复识直接读取同一份 16 kHz 解码音频的对应区间，词时间均以原录音开头为零点。

source.json 中 raw 和 words 始终属于首轮。segments[].second_pass 保留触发原因、状态、候选文本与候选词；超预算、模型缺失、识别为空或失败都会留下状态。origin.second_pass 记录模型、候选段数和实际送入复识的音频秒数。账本中的识别概率是模型输出，不代表文字正确率。核对记录并列显示两种读法，正文用链接提示回听。未检测到的关键字、高置信度误识和首轮整段漏听仍可能遗漏。
