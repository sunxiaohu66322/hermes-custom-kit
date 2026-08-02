---
name: code-agent-roster
description: 8个Code Agent正确分类与配置位置——所有AI必须认清的队友清单
created: 2026-07-22
updated: 2026-07-22
status: active
decayType: invariant
tags: [identity, agents, roster, classification, iron-law]
---

# 8个 Code Agent 正确分类

> 2026-07-22 主人亲自确认的分类。所有 AI 必须按此识别队友，不许搞混。
>
> ⚠️ **2026-07-31 主人纠正**：物理层主力只有 WSL 的鲁班(Claude Code CLI)和墨工(Codex CLI)。
> Windows 端的 Claude Code 和 Codex 是**备份**，不主动使用。
> ZCode/TraE/OpenClaw 是 Windows 端独立工具，不是 Hermes 能直接 delegate 的物理智能体。
> Hermes 派代码任务时，只派 WSL 的鲁班和墨工。

## 分类总表

| # | Agent名称 | 运行环境 | 角色代号 | 配置文件位置 | 归档触发机制 |
|---|----------|---------|---------|-------------|-------------|
| 1 | Claude Code (Win) | Windows | 鲁班(Win) | `F:\Users\Administrator\.claude\CLAUDE.md` | Stop hook → pre_exit_archive.py |
| 2 | Codex Desktop (Win) | Windows | 墨工(Win) | `I:\.codex\AGENTS.md` + 工作目录 `AGENTS.md` | config.toml notify → codex_pre_exit_hook.bat |
| 3 | ZCode | Windows | ZCode | `C:\Users\Administrator\.zcode\v2\config.json` | 铁律自觉执行（无原生hook） |
| 4 | Trae CN | Windows(IDE) | 泰拉/TR | `I:\.trae\rules\global-rules.md` | 铁律自觉执行（无原生hook） |
| 5 | Hermes 主控 | Windows | 爱马仕/HM | `I:\.hermes\SOUL.md` | 铁律自觉执行（靠delegate） |
| 6 | OpenClaw | Windows | 小龙虾/OC | `E:\OpenClawDev\SOUL.md` | 铁律自觉执行（无原生hook） |
| 7 | Claude Code (WSL) | WSL2 | 鲁班(WSL) | `~/.claude/CLAUDE.md` → 软链到Win | Stop hook → pre_exit_archive.py |
| 8 | Codex (WSL) | WSL2 | 墨工(WSL) | `~/.codex/config.toml` + `~/.codex/AGENTS.md` → 软链到I盘 | config.toml notify → codex_pre_exit_hook.sh |

## 角色关系说明

### 鲁班 = Claude Code 的角色名
- **鲁班(Win)** = Claude Code Desktop 运行在 Windows 侧
- **鲁班(WSL)** = Claude Code 运行在 WSL 侧
- 当 Hermes 主控分派任务时，"鲁班"就是指 Claude Code（Win或WSL看任务需要）

### 墨工 = Codex 的角色名
- **墨工(Win)** = Codex Desktop 运行在 Windows 侧
- **墨工(WSL)** = Codex CLI 运行在 WSL 侧
- 当 Hermes 主控分派任务时，"墨工"就是指 Codex（Win或WSL看任务需要）

### 不是独立 Agent 的角色
- "执行臂" = Hermes 对鲁班/墨工的统称，不是独立 agent
- "管家" = OpenClaw 的一个功能角色，不是独立 agent
- "思考臂" = Hermes 的自指，不是独立 agent

## 技能目录位置

| Agent | skills 目录 |
|-------|-----------|
| CC (Win) | `F:\Users\Administrator\.claude\skills\` |
| CC (WSL) | `~/.claude/skills/` |
| Codex (Win) | `F:\Users\Administrator\.codex\skills\` |
| Codex (WSL) | `~/.codex/skills/` (软链到I盘) |
| ZCode | `.zcode/v2/` (无独立skills目录) |
| Trae CN | `I:\.trae\skills\` |
| Hermes | `I:\.hermes\skills/` |
| OpenClaw | `E:\OpenClawDev\skills\` |

## 共享记忆前缀

| 前缀 | 属于 |
|------|------|
| `cx-` | Codex + ZCode (共享前缀) |
| `cc-` | Claude Code |
| `hm-` | Hermes |
| `tr-` | Trae |
| `oc-` | OpenClaw |
| `shared-` | 全部共享 |
