# 运行与交付

文字、SRT 和 Whisper JSON 路径只用 Python 3.10+ 标准库。使用脚本所在的 Python 安装音频依赖：

```powershell
python -m pip install "faster-whisper==1.2.1"
```

默认用 CPU int8 和多语种 base。代码仓库若带有本地 `.models/faster-whisper-base` 会优先使用；也可指定 `--model "模型目录"` 或环境变量 `ECHOQUILL_MODEL`。首次按模型名称运行会下载权重；已有完整模型时可加 `--offline`。本地 ASR 无需 API 密钥。文稿整理使用当前智能体的语言模型，所选宿主决定文本处理位置。

音频默认按时间切段，不识别发言人身份。单声道多人重叠或远场杂音可能造成漏字。时间戳来自识别器，只用作定位。给了字幕或手工转写时可以跳过 ASR。提供参考资料前，先把相关原文提取成文本，保留资料名称；不要为了纠错而自行虚构一份词表。

若需回听位置，渲染时传入原录音路径。相对路径保存在核对记录中；支持媒体片段链接的播放器能定位到对应秒数，其他播放器按标出的时间拖动。原来源与两个 Markdown 文档的相对位置应保留。

[转写引擎及许可证](https://github.com/SYSTRAN/faster-whisper/tree/v1.2.1) · [多语种 base 权重](https://huggingface.co/Systran/faster-whisper-base) · [NotebookLM 关于基于来源的笔记和报告](https://support.google.com/notebooklm/answer/16206563)
