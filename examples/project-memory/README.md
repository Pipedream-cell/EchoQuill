# 三场会议的项目记忆示例

本目录为虚构的验收数据。每个日期文件夹都有一份 source.json 和通过逐事实复核的 review.json。日期、姓名、预算均为示例值。

从仓库根目录执行：

```sh
python .agents/skills/echoquill/scripts/memory.py project.sqlite ingest examples/project-memory/2026-11-20/source.json examples/project-memory/2026-11-20/review.json --meeting M2026-11-20 --at 2026-11-20
python .agents/skills/echoquill/scripts/memory.py project.sqlite ingest examples/project-memory/2026-11-23/source.json examples/project-memory/2026-11-23/review.json --meeting M2026-11-23 --at 2026-11-23
python .agents/skills/echoquill/scripts/memory.py project.sqlite ingest examples/project-memory/2026-11-27/source.json examples/project-memory/2026-11-27/review.json --meeting M2026-11-27 --at 2026-11-27
python .agents/skills/echoquill/scripts/memory.py project.sqlite tasks --unresolved
python .agents/skills/echoquill/scripts/memory.py project.sqlite changes --since 2026-11-23 --until 2026-11-29
```

11 月 20 日分配给王明的数据库设计，在 23 日有在做的记录，在 27 日明确完成。李华的接口文档只有分配记录，返回 UNKNOWN。张三的前端联调有明确开始但尚未完成的发言，返回 IN_PROGRESS。

11 月 23 日批准八万元预算并明确取代原来的十万元。27 日撤回全员周一上线决定。两次查询变更均能取得旧决定和新发言的引文。项目数据库仅根据导入材料回答；查询结果中保留记录日期和证据定位。
