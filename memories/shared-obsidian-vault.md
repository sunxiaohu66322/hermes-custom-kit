---
name: shared-obsidian-vault
description: Obsidian 数据库位置和互动库结构
created: 2026-06-28
updated: 2026-06-28
status: active
source: user-correction
tags: [obsidian, vault, knowledge-base, ai-interactive]
decayType: invariant
---

## Obsidian 数据库（主人2026-06-28亲自指定）

### 主数据库位置
`G:\Users\Administrator\Documents\BaiduSyncdisk\obsidian`
- 这是主人现有的主数据库（资料库），有大量现有目录
- 现有目录编号 00-09（00收集箱、01工作项目、02电商知识库、03技术笔记、04个人生活、05企业资料、07每日摘录、08网页剪藏、09参考文献）
- 已装7个插件（含 smart-connections）
- 有 .smart-env AI索引目录
- 有 .kiro 配置

### AI 互动库（新加目录）
`G:\Users\Administrator\Documents\BaiduSyncdisk\obsidian\10-AI互动库`
- 编号 10，承接现有 00-09 编号体系
- 内容：
  - 01-关系图/全景关系图.canvas（264节点+15边）
  - 02-项目档案/（264个项目md）
  - 03-服务监控/（28个监控点）
  - 04-知识沉淀/（52个经验胶囊索引）
  - 05-任务索引/（28878条记忆索引）
  - 06-产出区/（产出物清单）
  - 同步脚本（sync_assets_to_obsidian.py, sync_sentinel_to_obsidian.py）
  - AGENTS.md / CLAUDE.md（多Agent上下文文件）

### 主人原话
"G:\Users\Administrator\Documents\BaiduSyncdisk\obsidian 这个是现在的数据库的地方。你这边做的话是做到这个数据库里面新加一个目录吧？我觉得还是不要到处乱摆数据，就合并在一起吧。"

### 避坑
- 不要在 I:\.obsidian-projects 建独立库（之前的错误做法）
- 不要到处乱摆数据，统一在主数据库里加目录
- 现有库的 .obsidian 配置不要覆盖


## 每日复盘自动同步（2026-07-21 主人指令）

### 机制
- Hermes cron 每天凌晨 1:00 执行 `obsidian-memory-cron.py`
- 脚本扫描当天 `memories/daily/YYYY-MM-DD.md` + 新增胶囊
- 将内容同步到 Obsidian `10-AI互动库/04-知识沉淀/daily/YYYY-MM-DD-复盘.md`
- 同步是单向的：Hermes 记忆库 → Obsidian（Obsidian 是展示层，不回写）

### 同步内容
1. 当天新增的经验胶囊（全文）
2. 当天 daily mirror 日记
3. 重要决策（从 Memos traces 提取，如果有）
4. 避坑教训（从胶囊的"避坑"字段提取）

### 禁止行为
- 不要把 Obsidian 当主存储（主存储是 memories/*.md + Memos DB）
- 不要在 Obsidian 里编辑后期望回写到记忆库（单向同步）
- 不要每次任务都同步（只每天凌晨批量同步一次）
