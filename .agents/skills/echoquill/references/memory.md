# 跨会议项目记忆

每个项目使用一份本地 SQLite 文件（Python 标准库）。用户要求追踪项目历史时，在该项目内选定固定数据库路径；把会议的实际日期和会议编号用于归档，未知日期先核实。新建数据库要先准备父目录。查询以只读方式打开已有库。

## 入库

```sh
python scripts/memory.py project.sqlite ingest source.json review.json --meeting M20261120 --at 2026-11-20T09:00
```

先读底稿并完成逐事实复核。入库程序核对引文、决策时间线以及追踪字段的复核结果。任一追踪条目未通过，本次会议整体暂缓。每次事件保留会议、日期、来源文件、引文、段号和可用的原音时间。SQLite 存储引用证据；原录音、附件与完整底稿仍按原路径归档。重复执行相同导入不会重复计数。修订既有会议时，用同一会议编号和 --replace；若修订破坏后续历史，整次事务回滚。旧会议可补录，引用其他会议的进度需先导入被引用的记录。

## 关联旧事项

先查询项目库，核对历史任务文本、负责人和原话。只有来源能定位同一事项时才沿用 track_id；同名任务或不同会议中相同的 D1 不自动合并。无法区分时先澄清，或保留普通讨论条目。每个任务和决策共用项目编号空间。新增字段进入 verify.py 的独立复核项，审阅者应检查链接实际指向哪项旧记录。

| 意图 | 草稿条目写法 |
|---|---|
| 新任务 | action；可指定 track_id，如 T-DB。照常填写 text、owner、due、evidence。 |
| 后续进度 | context；track_id 指向已有任务，progress 为 in_progress、completed 或 cancelled。 |
| 批准新决策 | decision 或 decision_event；可用 track_id 指定项目级决策编号。 |
| 新决策取代旧决定 | 新的批准条目用自己的 track_id，replaces 指向仍然生效的旧决策；引文须支持取代关系。 |
| 撤回以前的决策 | context；track_id 指向旧决策，progress 为 revoked。 |

单场多阶段决策沿用 decision_event；同一事项的事件使用同一项目编号。历史草稿无需补字段即可入库，任务和决策会取得会议范围内的编号，后续查询可取得实际 id。对普通条目补充追踪字段或进度后重新生成审阅表。完成、取消、否决、撤回、被取代都是终态。后续要建立新事项时使用新编号。

## 回答历史问题

```sh
python scripts/memory.py project.sqlite tasks --since 2026-11-16 --until 2026-11-22 --unresolved
python scripts/memory.py project.sqlite tasks --owner 王明 --as-of 2026-11-23
python scripts/memory.py project.sqlite changes --since 2026-11-23 --until 2026-11-29
python scripts/memory.py project.sqlite decisions --as-of 2026-11-27
```

以项目当地时间换算“上周”“本周”的实际起止日期。since 和 until 含首尾；任务按分配日期筛选，变更按发生日期筛选，决策按最近事件日期筛选。状态默认包含数据库中所有后续证据；回答“截至某日”时加 as-of 排除该日之后的记录。若同日有相互关联的多个会议，入库时提供时分，避免仅靠编号猜顺序。

tasks 的 UNKNOWN 表示分配后未见进度证据，IN_PROGRESS 表示原文明确进行中。--unresolved 同时返回这两类，作答时分开说明。COMPLETED 与 CANCELLED 都需要明确证据。changes 返回 before 与 after，可据其会议编号区分会内和跨会变更。回答时列出会议日期、来源文件、段号或时间及关键原话；没有相关记录时说明数据库覆盖范围。

## 争议记录

使用 `python scripts/memory.py project.sqlite disputes` 查询争议条目及核对证据。任务、决策与变更查询只回放有效事件。旧数据库保留历史视图，重新导入相同材料可补充审核状态。明确拒绝的追踪项会使本次导入整体回滚。
