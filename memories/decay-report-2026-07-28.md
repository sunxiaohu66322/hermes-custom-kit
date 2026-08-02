---
name: decay-report-2026-07-28
description: 记忆胶囊衰减巡检报告
created: 2026-07-28
tags: [memory, decay, 巡检, 报告]
---

# 衰减巡检报告 2026-07-28

## 概览

| 指标 | 数量 |
|------|------|
| 总胶囊 | 70 |
| 健康 | 50 |
| 归档候选(weight<0.2) | 20 |

## 分桶统计

| 桶 | 数量 |
|------|------|
| 🔴归档候选(<0.2) | ⚠️半衰(0.2-0.5) | ✅新鲜(>0.5) |
| 20 | 15 | 35 |

## 按类型统计

| 类型 | 总数 | 归档候选 | 说明 |
|------|------|---------|------|
| decision | 1 | 0 | 长期决定(架构选型) |
| derived | 53 | 20 | 短期手感(默认类型) |
| episodic | 1 | 0 |  |
| invariant | 15 | 0 | 长期铁律(如六智能体铁律) |

## 归档候选清单(weight 升序)

> 这些胶囊 weight<0.2,建议主人确认后移到 `memories/archive/`。
> 不自动删,只标记。

| weight | 类型 | 创建日期 | 文件 |
|--------|------|---------|------|
| 0.005 | derived | 2026-07-13 | cc-session-stop-summary-hook.md |
| 0.010 | derived | 2026-07-14 | cc-ai-factory-dispatch-overhaul.md |
| 0.010 | derived | 2026-07-14 | cc-switch-codex-launch-appid.md |
| 0.010 | derived | 2026-07-14 | codex-delegation-rules.md |
| 0.010 | derived | 2026-07-14 | guangdun-step-protocol.md |
| 0.010 | derived | 2026-07-14 | tr-course-correct-budget-block-fix.md |
| 0.019 | derived | 2026-07-15 | cc-wsl-ai-factory-dual-track.md |
| 0.019 | derived | 2026-07-15 | wsl-ai-factory-deploy.md |
| 0.066 | derived | 2026-07-17 | cc-codex-cli-400-websearch-tool-fix.md |
| 0.066 | derived | 2026-07-17 | cc-codex-watchdog-shared-v3.md |
| 0.066 | derived | 2026-07-17 | cc-switch-failover-fix.md |
| 0.066 | derived | 2026-07-17 | cc-wsl-adapter-v3-grab-reconnect.md |
| 0.118 | derived | 2026-07-18 | capability-route-card-hook.md |
| 0.118 | derived | 2026-07-18 | cc-hermes-link-repartition-20260718.md |
| 0.118 | derived | 2026-07-18 | cc-switch-control-mode-truth.md |
| 0.118 | derived | 2026-07-18 | cc-vision-mcp-setup.md |
| 0.118 | derived | 2026-07-18 | cd-skill-align-20260718.md |
| 0.118 | derived | 2026-07-18 | skill-hub-direct-trigger-scripts.md |
| 0.118 | derived | 2026-07-18 | skill-utf16-silent-failure.md |
| 0.118 | derived | 2026-07-18 | tasktree-real-port-9122.md |

## 处理建议

1. **归档候选**: 确认后执行 `mv memories/<文件> memories/archive/`(已确认 archive 目录存在)
2. **半衰中**: 关注但不处理,等下次巡检
3. **新鲜**: 正常使用

## 衰减参数参考

| 类型 | midpointDays | k | baseWeight | quality | 说明 |
|------|-------------|-------|-----------|---------|------|
| invariant | 45 | 0.22 | 1.1 | 1.0 | 长期铁律(如六智能体铁律) |
| derived | 7 | 0.65 | 1.0 | 0.95 | 短期手感(默认类型) |
| decision | 45 | 0.25 | 1.1 | 1.0 | 长期决定(架构选型) |
| user-model | 21 | 0.3 | 1.0 | 0.95 | 用户画像(主人偏好) |
| agent-model | 10 | 0.35 | 0.95 | 0.93 | AI 画像(AI 行为模式) |
| lesson | 7 | 0.45 | 0.9 | 0.9 | 短期教训(踩坑) |
