---
name: supervisor-zombie-cleaner-iron-rule
description: 僵尸清理器铁律：禁止杀gateway/bridge/hermes系统服务
created: 2026-06-09
updated: 2026-06-09
decayType: invariant
status: active
source: claude_code
tags: [bug, config, supervisor, gateway, zombie-cleaner, iron-rule]
---

## 症状

WebUI 频繁报 `ECONNREFUSED 127.0.0.1:18765`，所有运行中的任务断开。

## 根因

`HermesTaskSupervisor` 计划任务（每5分钟）调用 `supervisor.py` 扫描僵尸进程。`CLAUDE_KEYWORDS` 包含 `hermes_cli`，而 gateway 进程的 cmdline 正好是 `python -m hermes_cli.main gateway run`，被匹配为 Claude 进程。虽然 `is_protected_process()` 有保护列表，但保护不够彻底。

两个杀伤路径：
1. gateway 直接被标记为僵尸进程被杀
2. gateway 的父进程（某个 claude.exe）被标记为僵尸，`kill_proc_tree()` 连带杀了 gateway

## 修复

1. `PROTECTED_PROCESSES` 列表加入 `hermes_cli` — gateway 使用 `python -m hermes_cli.main gateway run`
2. `is_claude_process()` 增加双重检查 — 如果 cmdline 同时包含 `hermes_cli` + `gateway`，直接返回 False
3. `HermesTaskSupervisor` 计划任务禁用（临时措施，等代码修复验证后再启用）

## 铁律

**IRON RULE: 僵尸清理器永远不能杀 gateway、bridge、或任何 hermes 系统服务。**
**如果进程同时匹配 CLAUDE_KEYWORDS 和 PROTECTED_PROCESSES，PROTECTED 胜出。**

修改文件：`F:\Users\Administrator\.hermes\task_supervisor\supervisor.py`