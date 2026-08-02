---
name: shared-archive-iron-rule
description: 归档铁律详细展开——shared_rules.md 第一节归档铁律的配套操作手册（模板/胶囊格式/索引拆分细节）
created: 2026-07-22
updated: 2026-07-22
status: active
source: claude-code
tags: [archive, iron-law, capsule, index, template, detail]
decayType: invariant
---

# 归档铁律（详细展开版）

> 本文件是 [`shared_rules.md`](shared_rules.md) 第一节「归档铁律」的配套操作手册。
> 铁律本身（触发条件/流程/不值得归档标准）以 `shared_rules.md` 为单一真相源，
> 本文件只补 `shared_rules.md` 因 3000 字符上限省掉的细节：追加模板、胶囊格式、索引拆分规则。
> 各 Agent 配置文件引用本文件获取具体格式，不重复写铁律。

## 触发条件（详见 shared_rules.md 第一节）

会话结束 或 主人说：`存档` / `保存对话` / `对话存档` / `收工` / `先这样` / `/save` / `归档`。

## 值得归档（任一即归档）

- 修了 bug / 改了系统配置或架构
- 学到新坑点 / 新经验
- 新功能开发完成
- 主人明确说"记一下"

## 不值得归档（跳过）

- 纯问答 / 只读不改文件
- 跑命令无异常无新发现
- 已有胶囊覆盖的同类经验（→ 更新现有胶囊避坑区即可，不新建）

## 归档动作（值得归档时按序执行）

### 1. 追加会话存档记录

用 `memory.py` 的 `Memory.archive_session()`，或直接用 `mem_lock.py` 的 `atomic_append` 写入：

```
I:\.hermes\memories\shared-session-archive.md (Win)
/home/simon/.hermes/memories/shared-session-archive.md (WSL)
```

**追加模板**（来源 `shared-session-archive-rule.md`）：

```markdown
## {YYYY-MM-DD} | {Agent标识} | {简短主题}

**Agent**: {codex-desktop/codex-cli/claude-code-wsl/claude-code-win/trae/hermes/openclaw}
**时间**: {完整时间戳}
**Session ID**: {如果有}

### 完成事项
- {关键任务1}

### 关键决策/新规则
- {决策或新固化的规则}

### 涉及文件
- {重要文件路径}

### 待办/未完成
- {还没做完的事}

### 给其他 Agent 的备注
- {需要让其他 Agent 知道的事，没有就写"无"}
```

存档长度控制：文件超 200 行时，保留最近 50 条，旧条目归档到 `shared-session-archive-YYYY-MM.old`。

### 2. 重要经验提炼胶囊

仅当本次有"碰壁经验/决策推理/踩坑教训"时执行（琐碎操作不提炼）。

流程：`distill_capsule.py` 生成骨架 → 填空 → `validate_capsule.py` 校验 → `atomic_write` 写入 `memories/`。

**同时生成 Experience（技能蒸馏层）**：
```bash
python3 /mnt/j/SimonApp/AI-Workspace/active/20260729_skill_distillation/scripts/generate_experience.py \
  --task-desc "任务描述" --outcome success --agent hermes \
  --problem "问题" --solution "解决方案" --tools-used "terminal,write_file"
```
Experience 写入 `H:\skill-hub\00-canonical\experiences/`，重复≥3次后夜间 cronjob 自动生成 candidate skill。

**胶囊格式**（来源 `shared-memory-system-rule.md` 铁律1，单条体 ≤800 字节≈中文270字）：

```markdown
## [关键词] 一句话场景描述

- 触发: 碰到什么情况时读这条
- 判断: 一句话判断依据
- 行动: 该做什么（精确路径/命令用反引号 `code`）
- 避坑: 试过的无效方案
  - ❌ 方案A -> 失败原因
- 详情->: memos:tr_<trace_id> 或 相对memories/的文件路径
```

提炼骨架（从碰壁对话到胶囊）：现象1句→根因1句→试错❌列表→正解（精确到命令/路径）→教训1句原则。多次碰壁同一问题 → 合并1条，避坑区累积❌列表。

**详情指针铁律**：首选 `memos:tr_<id>`（内容寻址最稳），次选相对 `memories/` 路径，**禁止绝对路径**（`C:\...` `/home/...`）。

**校验铁律**：写入前必须跑 `validate_capsule.py`，校验不过 → 修正 → 再写。绝不跳过校验直接写。

**原子写铁律**：用 `mem_lock.py` 的 `atomic_write`/`atomic_append`，不直接覆盖写（并发会丢数据，facts.json 有历史教训）。

### 3. 索引更新

新胶囊关键词用 `memory.py` 的 `Memory.update_index()` 或 `atomic_append` 追加到 `INDEX.md`。
`INDEX.md`/`MEMORY.md` 一级索引表硬上限 50 行，超过按领域拆到 `memories/index-<领域>.md`。

### 4. 重要经验双写 Obsidian

重要 bug 修复 / 新部署服务 / 重要变更 → 同步写到 Obsidian 主库：
`G:\Users\Administrator\Documents\BaiduSyncdisk\obsidian\10-AI互动库\04-知识沉淀\`

## 禁止事项

- ❌ 把整段代码/PowerShell 塞进胶囊（移到详情层文件）
- ❌ 原始用户对话 dump 进记忆（Memos traces 已自动捕获，重复存=冗余）
- ❌ 新建无索引的记忆文件（孤岛=AI找不到=没存）
- ❌ 修改 Hermes 的 `facts.json`/`memos.db`（鲁班只读不写）
- ❌ 新建向量索引/l2_index.json（Memos 已有 FTS+向量，不重复造）

## 衰减规则

- 新胶囊默认 `decayType: derived`（7天半衰）
- 长期铁律标记 `decayType: invariant`（45天半衰）
- weight < 0.2 → 自动标记归档候选，移到 `trash/` 保留30天后删除
- `pinned: true` 的胶囊永不下放

## 脚本速查

| 工具 | 路径 | 作用 |
|------|------|------|
| 统一入口 | `I:\.hermes\scripts\memory\memory.py` | Memory 类：write_l1/archive_session/update_index/promote/demote |
| 校验 | `I:\.hermes\scripts\memory\validate_capsule.py` | 写入前强制格式校验 |
| 原子写 | `I:\.hermes\scripts\memory\mem_lock.py` | atomic_write / atomic_append（并发安全） |
| 生成骨架 | `I:\.hermes\scripts\memory\distill_capsule.py` | 生成胶囊骨架 |
| 衰减扫描 | `I:\.hermes\scripts\memory\decay_scan.py` | 扫描低权重胶囊标记归档候选 |
| 健康检查 | `I:\.hermes\scripts\memory\health_check.py` | 记忆系统健康度 |

> 路径在 WSL 下把 `I:\` 换成 `/mnt/i/`。
