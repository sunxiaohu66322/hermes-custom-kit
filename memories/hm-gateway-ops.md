---
name: hm-gateway-ops
description: Hermes Gateway 运维：启动/重启/状态，端口，进程管理
created: 2026-06-08
updated: 2026-06-08
decayType: invariant
status: active
source: hermes
tags: [hermes, gateway, ops, restart, service]
---

## Gateway 基本信息

- **管理方式**: Windows Scheduled Task (`Hermes_Gateway`)
- **状态查询**: `hermes gateway status`
- **启动**: `hermes gateway start` (通过 Scheduled Task)
- **停止**: `hermes gateway stop`
- **重启**: `hermes gateway restart`

## 相关服务端口

| 服务 | 端口 | 进程 |
|------|------|------|
| Hermes Web UI | 8648 | node.exe (hermes-web-ui) |
| Agent Bridge | 18765 | python (hermes_bridge.py) |
| Dashboard | 9119 (默认) | hermes dashboard |
| 记忆管家 | 8790 | cron 5min |

## Gateway 重启后注意事项

- MCP 进程会重新读取 `.env` 中的 API key
- Agent Bridge 如果挂了需要手动重启
- 检查 `hermes gateway status` 确认 running

## Scheduled Jobs

3 个 active，4 个 total。通过 `hermes cron` 管理。

## 日志位置

- `I:\.hermes\logs\gateway.log`
- `I:\.hermes\logs\gateway-exit-diag.log`
- `I:\.hermes\logs\agent.log`
- `I:\.hermes\logs\errors.log`
