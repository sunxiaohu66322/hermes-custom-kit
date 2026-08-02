---
name: shared-five-agents-iron-rule
description: 六智能体铁律——任何智能体/编程软件相关设定必须一做六份，六个都要同步配置（原名five，2026-06-21扩展为six，2026-07-28纳入WorkBuddy为7）
created: 2026-06-21
updated: 2026-06-21
status: active
source: both
tags: [iron-rule, agents, config, six-agents]
decayType: invariant
---

# 六智能体铁律

## 触发
任何涉及智能体设定、编程软件配置、规则注入、插件安装的操作

## 判断
操作影响任一编程智能体的行为/配置时，必须同步到全部7个（6核心智能体+WB，WB编号为第9号含工具类计数）

## 行动
一做七份，7个智能体（6核心+WB）必须全部同步配置：

| # | 智能体 | 代号 | 配置注入点 | 规则文件 |
|---|--------|------|-----------|----------|
| 1 | **Hermes** | 爱马仕/鸿蒙(HM) | `/home/simon/.hermes/SOUL.md` | SOUL.md |
| 2 | **Claude Code** | 鲁班/CC | `/mnt/f/Users/Administrator/.claude/CLAUDE.md` | CLAUDE.md |
| 3 | **Codex** | 墨工/CD | `/mnt/i/.codex/AGENTS.md` (项目根) | AGENTS.md |
| 4 | **OpenClaw** | 小龙虾/OC | `/mnt/f/Users/Administrator/.openclaw/workspace/SOUL.md` | workspace/SOUL.md |
| 5 | **ZCode** | Z | `/mnt/d/Users/Administrator/.zcode/AGENTS.md` | AGENTS.md |
| 6 | **TRaE** | Carry/泰拉(TR) | 工作区 `.trae/rules/*.md`（自动加载） | rules/*.md |
| 7 | **WorkBuddy** | WB | `/mnt/f/Users/Administrator/.workbuddy/SOUL.md` | SOUL.md/IDENTITY.md/USER.md |

**注意**：
- ZCode 底层用 Claude Code 引擎，共用 `~/.claude/` plugin 和 hook 体系，plugin 安装自动同步
- 但 ZCode 有独立的 AGENTS.md，文本规则需手动追加
- Codex 也有 plugin 体系（`~/.codex/plugins/`），安装命令用 `codex plugin add`（不是 install）
- OpenClaw 没有 plugin 系统，只能通过 workspace/SOUL.md 注入规则
- Hermes 通过 SOUL.md + 记忆系统注入，写代码时在指令中传递"遵循懒刀规则"
- **TRaE(Carry/泰拉-TR)** 无全局人格文件，规则靠**工作区级** `.trae/rules/*.md` 自动加载。主工作区 `/mnt/d/simonAPP/`，全局规则放 `/mnt/d/simonAPP/.trae/rules\`。换工作区需在新根建 `.trae/rules/`。

## 避坑
- 只改了3个忘了几个 = 没做完（标准是6个全改）
- ZCode 和 Claude Code 共用 plugin 但 AGENTS.md 是独立的
- Codex 的 plugin 命令是 `add` 不是 `install`
- OpenClaw 没有 plugin 机制，只能改 SOUL.md
- /mnt/i/.codex/AGENTS.md 权限可能受限，用 python pathlib 写入代替 Edit 工具
- **TRaE 没有全局注入点**，靠 `.trae/rules/` 逐工作区注入；换工作区=丢规则，要固定主工作区
- **`F:\Users\Administrator\.hermes` 是 junction 指向 `I:\.hermes`，同一个目录**——别误判成两套不一致

- **WorkBuddy(WB)** 是闭源桌面IDE，只有本机文件可改(SOUL/IDENTITY/USER.md)，核心运行时和云端记忆在服务端
- WB 不入 Hermes 编排图（无 headless CLI/API），是手动驱动的第 9 号成员（6核心+WB=7个智能体，编号含工具类计为第9号）
- WB 的同步脚本：`I:\.hermes\scripts\memory\sync_wb_persona.ps1`（AGENTS.md变更→WB SOUL.md标记段同步）
- WB 记忆桥接：`I:\.hermes\scripts\memory\wb_bridge.ps1`（WB本地记忆→合规胶囊→hermes共享库）

## 详情->
- 懒刀安装记录: cc-ponytail-lazy-knife.md
- 先搜再做铁律: shared-search-first-rule.md
- TRaE 接入指引: shared-trae-onboarding.md
- 2026-06-21 建立（五），基于懒刀(Ponytail)配置实践
- 2026-06-21 扩展为六，纳入 TRaE(Carry/泰拉-TR)