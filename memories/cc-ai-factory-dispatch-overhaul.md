---
name: cc-ai-factory-dispatch-overhaul
description: AI工厂派发链路全面改造P0+P1+P2全部完成
created: 2026-07-14
updated: 2026-07-14
status: active
source: claude_code
tags: [ai-factory, delegation, routing, claude-code, acp, dispatch]
decayType: decision
---

# AI 工厂派发链路改造 — 全部完成 (2026-07-14)

## 改动清单

### P0-1: 8个profiles同步 ✅
- max_turns: 90→500, dispatch_interval: 60→15, acp_command: claude, dispatch-guard enabled
- developer_main model: xopglm51→xopglm52
- stale_timeout分级: lead/PM/reviewer=3600s, developer/coder/memory=1800s, tester=1200s
- 备份: *.bak.20260714

### P0-2: dispatch-guard v1.2 ✅
- 扩展正则: +echo/printf/cat>/node -e/make/cmake/deno/bun/dotnet
- 审计日志: I:\.hermes\.dispatch_audit\YYYYMMDD.jsonl
- post_tool_call: 验证delegate_task实际路由模型，走弱模型则告警
- 派发度量: I:\.hermes\.dispatch_metrics\YYYYMMDD.jsonl
- 健康检查: 启动时检查claude CLI在PATH
- 配置漂移检测: 启动时检查profiles和主config的max_turns是否一致
- 硬阻断: DISPATCH_GUARD_BLOCK=1环境变量控制，对非default+非编码profile返回block

### P0-3: delegate_tool.py路由修复 ✅ (最大发现)
- 根因: _resolve_delegation_credentials返回dict没有"command"/"args"键
- 导致: acp_command: claude配了但不生效，delegate走讯飞API而非Claude Code
- 修了3个return路径都加cfg.get("acp_command")/cfg.get("acp_args")

### P2-3: anti-loop-breaker v1.1 ✅
- 白名单: write_file/patch/execute_code/read_file/search_files/terminal不算循环
- 豁免条件: 70%+是白名单工具 + 有进展(指纹不同) + ≤8轮

## 需要主人做
重启Hermes Gateway让改动生效: nssm restart HermesGateway

## 硬阻断开关
默认关闭。要开启: 设置环境变量 DISPATCH_GUARD_BLOCK=1

## Why: 主人要求Hermes做统筹、鲁班做编码
## How to apply: dispatch-guard自动拦截+审计，delegate_task走Claude Code ACP，漂移检测防配置退化
