---
name: hm-terminal-config
description: Hermes Terminal 后端配置（local powershell, SSH, shell 硬编码问题）
created: 2026-06-08
updated: 2026-06-08
decayType: decision
status: active
source: hermes
tags: [hermes, terminal, ssh, shell, powershell]
---

## Terminal 配置 (2026-06-07)

- **后端**: local
- **Shell**: powershell.exe
- **持久化**: 关闭
- **Shell 设置被忽略**: `_find_shell` 硬编码
- **Git Bash**: `HERMES_GIT_BASH_PATH=C:\Git\bin\bash.exe`

## SSH 配置

- 103 号本机: `administrator@192.168.0.103`
- 101 号 Linux: `simon@192.168.0.101`
- 102 号辅助机: `administrator@192.168.0.102`
- SSH 命令模板: `ssh -o StrictHostKeyChecking=no`

## 已知问题

- shell 设置被忽略（`_find_shell` 硬编码），需要显式设置 `HERMES_GIT_BASH_PATH`
- 任务聚焦问题（2026-06-07）：修复 terminal SSH 后端时跑偏去诊断 API key 问题
