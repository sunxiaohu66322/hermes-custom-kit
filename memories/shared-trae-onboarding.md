---
name: shared-trae-onboarding
description: TRaE(Carry/泰拉-TR)接入六智能体体系指引——规则注入机制与差异
created: 2026-06-21
updated: 2026-06-21
status: active
source: both
tags: [trae, tr, onboarding, six-agents]
decayType: invariant
---

## [trae-onboarding] TRaE(Carry/泰拉-TR)怎么读规则——与其他5个不同

- 触发: 给TRaE加/改规则、或"六智能体同步配置"时
- 判断: TRaE无全局人格文件，注入靠工作区 .trae/rules/*.md
- 行动:
  1. 共享铁律写进 D:\simonAPP\.trae\rules\shared-hub-rules.md(自动加载)
  2. F:\Users\Administrator\.hermes 是junction→I:\.hermes，记忆库唯一
  3. 校验/原子写脚本在 I:\.hermes\scripts\memory\(均存在)
  4. 换工作区→新根必须建 .trae/rules/，否则丢规则
- 避坑:
  - ❌ 误判"SOUL在C盘I盘不一致" → junction同一文件
  - ❌ 断言validate_capsule.py不存在 → 动手前先Test-Path
  - ❌ 改Ai_zhishiku\soul.md → 旧CC副本，应改共享记忆库
- 详情->: shared-five-agents-iron-rule.md