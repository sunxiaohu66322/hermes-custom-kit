---
name: decay-report-2026-08-02
description: 记忆胶囊衰减巡检报告
created: 2026-08-02
tags: [memory, decay, 巡检, 报告]
---

# 衰减巡检报告 2026-08-02

## 概览

| 指标 | 数量 |
|------|------|
| 总胶囊 | 144 |
| 健康 | 139 |
| 归档候选(weight<0.2) | 5 |

## 分桶统计

| 桶 | 数量 |
|------|------|
| 🔴归档候选(<0.2) | ⚠️半衰(0.2-0.5) | ✅新鲜(>0.5) |
| 5 | 8 | 131 |

## 按类型统计

| 类型 | 总数 | 归档候选 | 说明 |
|------|------|---------|------|
| decision | 23 | 1 | 长期决定(架构选型) |
| derived | 43 | 3 | 短期手感(默认类型) |
| episodic | 1 | 1 |  |
| invariant | 72 | 0 | 长期铁律(如六智能体铁律) |
| lesson | 5 | 0 | 短期教训(踩坑) |

## 归档候选清单(weight 升序)

> 这些胶囊 weight<0.2,建议主人确认后移到 `memories/archive/`。
> 不自动删,只标记。

| weight | 类型 | 创建日期 | 文件 |
|--------|------|---------|------|
| 0.010 | derived | 2026-07-19 | desktop-location-rule.md |
| 0.019 | episodic | 2026-07-20 | cc-baidu-netdisk-cleanup-temp.md |
| 0.019 | derived | 2026-07-20 | cd-wake-bridge-port-expansion-20260720.md |
| 0.066 | derived | 2026-07-22 | wsl-capability-unlock-20260722.md |
| 0.083 | decision | 2026-06-08 | hm-terminal-config.md |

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
