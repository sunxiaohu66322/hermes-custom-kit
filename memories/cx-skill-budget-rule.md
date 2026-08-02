---
name: cx-skill-budget-rule
description: Codex专属Skill预算规则——AGENTS.md精简+Skill加载保护
created: 2026-06-14
updated: 2026-06-14
status: active
source: codex
tags: [skill, budget, context-compression, codex, agents-md]
decayType: invariant
---

## 背景

2026-06-14 已精简 AGENTS.md 中 Skills 描述（节省 58%，~1000字符）。
本文件是 Codex 专属执行细则，配合 shared-skill-budget-rule.md 使用。

## Codex 专属规则

### 规则1：AGENTS.md Skill 条目格式
```
- skill-name: 触发条件（≤15字）
```
完整描述在 SKILL.md 中，按需加载。

### 规则2：定期自查
每次修改 AGENTS.md 后，确认 Skill 部分总字符数 < 2000。
检查命令：
```powershell
Select-String -Path "C:\Users\Administrator\.codex\AGENTS.md" -Pattern "^- " | Measure-Object -Line
```

### 规则3：新 Skill 加入时
1. 先在 SKILL.md 写完整描述
2. 在 AGENTS.md 只加一行名称+触发条件
3. 检查总字符数不超预算

### 规则4：上下文压缩检测
当出现以下信号时，说明 Skill 可能已被压缩丢弃：
- Agent 突然"忘记"之前能用的 Skill
- 工具调用出现 NotEnoughCvError
- 响应时间 > 5 秒且质量下降

应对：显式重新触发关键 Skill（P0/P1）。

## 优先级（P0必须常驻AGENTS.md）
- P0: douyin-one-click-pipeline, verification-before-completion
- P1: brainstorming, systematic-debugging, test-driven-development
- P2: 其余 skills