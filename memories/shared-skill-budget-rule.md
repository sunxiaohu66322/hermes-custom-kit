---
name: shared-skill-budget-rule
description: Skill描述长度预算规则——精简AGENTS.md中的Skill描述，防止上下文压缩后丢失
created: 2026-06-14
updated: 2026-06-14
status: active
source: codex
tags: [skill, budget, context-compression, agents-md, hermes]
decayType: invariant
---

## 背景

2026-06-14 抖音视频分析揭示了 Claude Agent SDK 的三个隐藏坑：
1. Skill 加载有字符预算限制（约 8000 字符），超出后只保留名称丢弃描述
2. Skill 描述以 User 角色注入，上下文压缩时会被丢弃（System 角色可保留）
3. 长对话中 Skill 调用不稳定，根因就是上述两个问题叠加

当前 Simon 的 Codex AGENTS.md 中 Skill 描述过于冗长，已精简（节省约 1000 字符）。

## 核心规则（固化）

### 规则1：AGENTS.md 中 Skill 描述必须精简
- 每个 Skill 只保留：**名称 + 一行触发条件（≤15字）**
- 完整描述统一放 SKILL.md 文件（按需加载）
- 目标：让所有 Skill 描述总和远低于 8000 字符预算

### 规则2：Hermes 创建新 Skill 时
- SKILL.md：可以写详细（这是按需加载的，不占用预算）
- AGENTS.md 中的条目：只能写 **名称 + 一行触发条件**
- 禁止在 AGENTS.md 中写超过 1 行的 Skill 描述
- 示例格式：`- skill-name: 触发条件（≤15字）`

### 规则3：优先级管理
- P0（必须常驻）：douyin-one-click-pipeline, verification-before-completion
- P1（高频）：brainstorming, systematic-debugging, test-driven-development
- P2（按需）：其余 skills
- P0/P1 的触发条件描述优先保留在 AGENTS.md

### 规则4：长任务中 Skill 重新注入
- 超过 20 轮对话或上下文压缩后，关键 Skill 需显式重新触发
- 工作流检查点中主动调用 P0/P1 skill

## 验证方法

定期检查 AGENTS.md 中 Skill 部分的总字符数：
```bash
# 在 AGENTS.md 所在目录
grep -c "^- \*\*" AGENTS.md  # 统计 Skill 条目数
```
目标：Skill 条目总字符数 < 2000（给其他指令留预算）

## 相关记忆

- cx-error-log.md: 如果 Skill 调用再次不稳定，记录具体现象
- shared-error-log.md: 跨 Agent 的经验共享