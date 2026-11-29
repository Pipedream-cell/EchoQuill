# 双人录音的发言归属检查

输入为项目自带的双人合成会议，时长 23.58 秒。两次使用同一份音频、同一 base 模型和英语转写配置，仅改变是否提供已知人数。[录音](../team-review/team-review.wav) · [录音制作说明](../team-review/README.md) · [已知两人的完整结果](source.json)

| 设置 | 输出 | 观察 |
|---|---|---|
| 自动估计人数 | 1 个编号 | 两种声音被合并。 |
| 已知人数为 2 | 2 个编号，8 个发言区间 | Speaker 02 在 2.93–5.89 秒和 14.49–16.10 秒发言；其余 6 个区间标为 Speaker 01。 |

录音制作说明记载第一次打断有 0.65 秒重叠。模型把这里判成先后发言，未恢复这次重叠。尽管 base 漏掉了第一句中文插话，发言时间线仍保留了 Speaker 02 的区间，方便回听。11.17 秒附近是 Speaker 01 说 Alex 会发送清单；Alex 是行动负责人，发言者保留匿名。两次运行都未提供姓名映射。

从仓库根目录执行以下命令，将最后两个参数替换为本地模型路径。自动估计人数时省略 --num-speakers 2。

```sh
python .agents/skills/echoquill/scripts/prepare.py examples/team-review/team-review.wav runs/speakers.json --language en --model base --num-speakers 2 --diarize model.onnx wespeaker_en_voxceleb_resnet34.onnx
```

运行环境为 CPU、sherpa-onnx 2.0.3、pyannote segmentation 3.0、WeSpeaker ResNet34 VoxCeleb。单例观察未计算整体说话人分离错误率。
