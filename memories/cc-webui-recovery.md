---
name: cc-webui-recovery
description: Hermes WebUI崩溃/白屏恢复流程
created: 2026-06-18
updated: 2026-06-20
decayType: invariant
status: active
source: claude_code
tags: [webui, recovery, crash, vite, gateway]
---

## [webui-recovery] Hermes WebUI白屏/崩溃恢复

- 触发: WebUI白屏、加载失败、接口500
- 判断: 三层排查——Vite开发服务器/Gateway服务/state.db
- 行动: 1.`netstat -ano|findstr 8100` 确认Vite在跑 2.`nssm status HermesGateway`/`hermes gateway status` 3.查 `I:\.hermes\gateway_run.log` 尾部错误 4.state.db损坏则用 `state.db.pre-cleanup` 备份恢复
- 避坑:
  - 直接重启Gateway不查日志 → 同样错误反复
  - 删state.db重建 → 丢任务历史，优先用备份
- 详情->: memories/archive/cc-webui-recovery.md
