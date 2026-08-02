---
name: decay-report-2026-06-28
description: 记忆胶囊衰减巡检报告
created: 2026-06-28
tags: [memory, decay, 巡检, 报告]
---

# 衰减巡检报告 2026-06-28

## 概览

| 指标 | 数量 |
|------|------|
| 总胶囊 | 35 |
| 健康 | 25 |
| 归档候选(weight<0.2) | 10 |

## 分桶统计

| 桶 | 数量 |
|------|------|
| 🔴归档候选(<0.2) | ⚠️半衰(0.2-0.5) | ✅新鲜(>0.5) |
| 10 | 14 | 11 |

## 按类型统计

| 类型 | 总数 | 归档候选 | 说明 |
|------|------|---------|------|
| derived | 35 | 10 | 短期手感(默认类型) |

## 归档候选清单(weight 升序)

> 这些胶囊 weight<0.2,建议主人确认后移到 `memories/archive/`。
> 不自动删,只标记。

| weight | 类型 | 创建日期 | 文件 |
|--------|------|---------|------|
| 0.000 | derived | 2026-05-30 | cc-baidu-netdisk.md |
| 0.000 | derived | 2026-06-07 | cx-model-tier-xfyun-maas.md |
| 0.000 | derived | 2026-06-08 | cc-ecnnrefused-18765-fix-summary.md |
| 0.000 | derived | 2026-06-08 | hm-gateway-ops.md |
| 0.000 | derived | 2026-06-08 | hm-model-config.md |
| 0.000 | derived | 2026-06-08 | hm-terminal-config.md |
| 0.000 | derived | 2026-06-09 | cc-supervisor-zombie-cleaner-rule.md |
| 0.001 | derived | 2026-06-11 | cx-error-log.md |
| 0.010 | derived | 2026-06-14 | hm-identity.md |
| 0.118 | derived | 2026-06-18 | cc-webui-recovery.md |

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
