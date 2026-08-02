---
name: shared-session-archive-rule
description: 三方统一会话存档规则——任一Agent存档时追加记录，启动时读取其他端的动态
created: 2026-06-14
updated: 2026-06-14
status: active
source: codex
tags: [session, archive, cross-agent, handoff]
decayType: invariant
---

## 背景

Hermes/Claude Code/Codex 三个 AI 终端各自独立运行，但共享同一套记忆系统。
需要一套轻量机制让任一 Agent 的会话存档对其他端可见。

## 核心设计（极简）

**不搞数据库同步，不搞 API 调用。用文件追加，跟 shared-error-log 一样。**

### 存档文件

`F:\Users\Administrator\.hermes\memories\shared-session-archive.md`

### 写入规则

每次对话结束时（用户说"存档"/"保存对话"/"对话存档"/"/save"），当前 Agent 在此文件末尾**追加**一条记录：

```markdown
## {YYYY-MM-DD} | {Agent标识} | {简短主题}

**Agent**: {hermes/codex/claude_code}
**时间**: {完整时间戳}
**Session ID**: {如果有}
**终端**: {telegram/codex-desktop/claude-cli}

### 完成事项
- {关键任务1}
- {关键任务2}

### 关键决策/新规则
- {决策或新固化的规则}

### 涉及文件
- {重要文件路径}

### 待办/未完成
- {还没做完的事}

### 给其他 Agent 的备注
- {需要让其他 Agent 知道的事，没有就写"无"}
```

### 读取规则

任一 Agent 启动时（或用户说"同步"/"最近动态"时）：
1. 读 `shared-session-archive.md` 的最后 5 条记录
2. 关注"给其他 Agent 的备注"部分
3. 如果发现与自己相关的待办，主动跟进

### 存档长度控制

- 文件超过 200 行时，保留最近 50 条，归档旧条目到 `shared-session-archive-YYYY-MM.old`
- 不无限增长

### 触发词（三端统一）

- "存档" / "保存对话" / "对话存档"
- "session-archive" / "/save"
- "同步"（读取其他端的最新动态）

## 与各端现有存档机制的关系

| 端 | 现有机制 | 新增 |
|----|---------|------|
| Hermes | session-archive skill → state.db | 追加到 shared-session-archive.md |
| Codex | save-session → session-data/*.tmp | 追加到 shared-session-archive.md |
| Claude Code | 无 | 追加到 shared-session-archive.md |

**不替代现有机制，只追加共享层的记录。**