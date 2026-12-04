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

默认运行 base 首轮转写，保存每个识别词的 word、start、end 和 probability。默认完成首轮即返回。显式配置复识模型后，低于 0.55 的词前后三个词内若出现数字或金额、日期、否定、姓名线索或指定术语，整段进入候选。按最低相关词概率优先，选取能放进剩余预算的片段，默认最多再识别 90 秒音频。该数值指送入模型的音频长度，实际计算耗时取决于设备。

```sh
python -X utf8 scripts/prepare.py meeting.wav source.json --language zh --second-model small --second-pass-seconds 45 --term 王明 --term 排班系统
```

候选出现时才加载复识模型。用 `--second-model` 或 `ECHOQUILL_SECOND_MODEL` 显式启用；只希望单次使用 small 时指定 `--model small`。两个模型共用 `--offline` 设置。可用 `--no-second-pass` 单独运行首轮。复识直接读取同一份 16 kHz 解码音频的对应区间，词时间均以原录音开头为零点。

source.json 中 raw 和 words 始终属于首轮。segments[].second_pass 保留触发原因、状态、候选文本与候选词；超预算、模型缺失、识别为空或失败都会留下状态。origin.second_pass 记录模型、候选段数和实际送入复识的音频秒数。账本中的识别概率是模型输出，不代表文字正确率。核对记录并列显示两种读法，正文用链接提示回听。未检测到的关键字、高置信度误识和首轮整段漏听仍可能遗漏。


## 任务驱动试用

从本技能目录执行。草稿沿用 editor.md 的 items、kind、evidence 格式，可先不填 review。

```sh
python scripts/prepare.py meeting.wav source.json --task-ready
# 宿主按用户所需文档编写 draft.json，每个条目引用首轮逐字原话。
python scripts/task_asr.py meeting.wav source.json draft.json task-source.json
python scripts/verify.py task-source.json draft.json review.json
# 宿主核对并填写 review.json。
python scripts/render.py task-source.json review.json notes --audio meeting.wav
```

仅检查草稿引用的原文。用类别重要性乘以识别风险，默认阈值 0.60。批准事项、行动项及未决问题的重要性高于背景说明。识别风险来自引文对应词的置信度、关键字段、中英文粘连、异常重复。分值是启发式优先级。对同一来源的多条事实合并为一次重听，按分数降序选择。两端各补 0.6 秒语境，仅保留词中心位于目标段内的候选。原始文字始终保留。

默认 `--audio-ratio 0.05`、`--time-ratio 0.15`，两者分别限制累计音频长度和相对首轮的额外推理时间。录音摘要、任务选择与模型启动也消耗时间预算，子进程到期终止；文件读写和进程回收可能使总耗时略长。超预算与失败在核对记录标明。可指定 `--model`（默认 small）、`--offline`、重复 `--term`。短录音可为对照实验显式放宽预算。重听与首轮是分开的进程，只在有可执行窗口时重新解码音频并加载一次模型。旧底稿缺少录音指纹与首轮时间，需重新使用 --task-ready。窗口本身不存在、事实被初稿遗漏或语义问题与听写无关时，该流程无法恢复证据。


## 说话人分离与姓名确认

音频流程可选用 sherpa-onnx 在本地运行 pyannote 分割模型与 WeSpeaker 声纹模型。先在同一 Python 环境安装下列依赖，下载分割压缩包中的 model.onnx 和声纹模型文件。模型路径需为本地文件。[分割模型](https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-segmentation-models/sherpa-onnx-pyannote-segmentation-3-0.tar.bz2) · [声纹模型](https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/wespeaker_en_voxceleb_resnet34.onnx)

```sh
python -m pip install sherpa-onnx==2.0.3
python scripts/prepare.py meeting.wav source.json --diarize model.onnx wespeaker_en_voxceleb_resnet34.onnx
```

已知有两位发言人时添加 `--num-speakers 2`；省略时由聚类估计，短录音上人数可能偏少或偏多。每份录音独立从 Speaker 01 编号。底稿 origin.diarization.turns 给出整段录音的发言时间线，包括没有转写文本的发言。segment 和 word 的 attribution 记录归属；只有一个编号覆盖该区间至少 60% 时才标为单人。不同人先后出现标为 change，同时出现标为 overlap，无充分覆盖标为 unknown。模型未检出的重叠会被漏标。

用户回听后明确确认，例如 Speaker 01 是王明时，再运行：

```sh
python scripts/speakers.py source.json confirmed.json --confirm "Speaker 01=王明"
```

可重复传入 --confirm。使用 confirmed.json 重新生成逐事实复核表，完成复核后渲染。核对记录保留匿名编号、已确认的姓名和发言区间。没有映射的发言人保留匿名。姓名映射与声纹编号绑定到本份底稿。

### W3C CSS 工作组纪要（本地 HTML）

使用 `python scripts/prepare.py minutes.html source.json --w3c-css-agenda` 导入保存下来的 CSSWG scribe HTML。此模式不访问网络，按完整的议程段落保存原文，并记录每段的顺序、标题、锚点和内容哈希；目录和决议汇总不会重复进入底稿。文本、字幕和语音输入不会获得 HTML 议程结束标记。文件没有 W3C 纪要结构、议程编号不唯一或正文未闭合时，导入会报错。

针对原文明确退回的议题，接受有限的编号、标题和交接格式。若同一议程已有正式子决定，只可在原文明确表明有未决部分时，核验「剩余讨论被退回」，不可写成整个议题未决定。独立核验遇到扩展输入越限时，可用同一议题内的原文标题、编号和交接指令重新推理；不会缩掉同一会议的后文检查，也不覆盖明确矛盾或仍无评估的结果。
