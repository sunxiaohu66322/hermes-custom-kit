---
name: cc-skill-budget-rule
description: Claude Code专属Skill预算规则——Skill描述精简+上下文压缩防护
created: 2026-06-14
updated: 2026-06-14
status: active
source: codex
tags: [skill, budget, context-compression, claude-code]
decayType: invariant
---

## 背景

2026-06-14 抖音视频分析+DeepSeek审查确认：Claude Agent SDK 中 Skill 描述受字符预算限制（~8000字符），且以 User 角色注入会在上下文压缩时丢失。

此规则与 shared-skill-budget-rule.md 配套，但我（Claude Code）有自己的 CLAUDE.md 需要同样遵守。

## 核心规则

### 规则1：CLAUDE.md 中 Skill 描述精简
- 每个 Skill 只保留：名称 + 一行触发条件（≤15字）
- 完整描述放 SKILL.md 文件（按需加载）
- 目标：Skill 条目总字符 < 2000

### 规则2：创建新 Skill 时
- SKILL.md 可以详细写
- CLAUDE.md 中只写名称 + 触发条件
- 禁止在 CLAUDE.md 中写 >1 行的 Skill 描述

### 规则3：长任务 Skill 保护
- 超过 20 轮对话后，关键 Skill 显式重新触发
- 不要在长任务中依赖"之前加载过"的 Skill

## 与 shared-skill-budget-rule.md 的关系

shared 版本是跨 Agent 的总规则，本文件是 Claude Code 专属的执行细则。
冲突时以 shared 版本为准。