---
name: cc-ecnnrefused-18765-fix-summary
description: Claude Code连不上agent-bridge(127.0.0.1:18765)根因与修复
created: 2026-06-08
updated: 2026-06-20
decayType: invariant
status: active
source: claude_code
tags: [claude-code, econnrefused, agent-bridge, bugfix, port-18765]
---

## [cc-bridge-18765] Claude Code报ECONNREFUSED 127.0.0.1:18765

- 触发: CC启动报"Error connecting to 127.0.0.1:18765"或agent任务无响应
- 判断: agent-bridge进程未运行或端口被占/被防火墙拦
- 行动: 检查 `Get-Process|Where Name -like "*bridge*"` → 未运行则启动bridge服务 → 检查 `netstat -ano|findstr 18765` 确认监听 → 防火墙放行
- 避坑:
  - 只重启CC → bridge没起来还是会失败
  - 改CC配置换端口 → 治标，根因是bridge进程
- 详情->: memories/archive/cc-ecnnrefused-18765-fix-summary.md
