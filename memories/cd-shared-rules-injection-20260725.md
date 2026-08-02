---
name: cd-shared-rules-injection-20260725
description: Codex总规则统一从I盘shared_rules.md注入+技能从H盘SkillHub分发,撤销3个手写插件
created: 2026-07-25
updated: 2026-07-25
status: active
source: codex
tags: [iron-rule, shared-rules, skill-hub, plugin-cleanup, injection, architecture]
decayType: derived
---

## [shared-rules-injection] 总规则I盘注入+技能H盘分发

触发: Codex/Claude启动时需自动加载铁律,旧手写插件规则与shared_rules.md重复且不同步

判断: shared_rules.md是总规则真相源(I盘),Skill Hub(H盘)只管技能/MCP分发,两者分工不混淆

行动:
1. Codex skills软链→H盘20-codex(1→48技能)
2. 新建shared-rules-injector插件,SessionStart读I盘shared_rules.md+编码铁律注入
3. 删iron-rules-guard/script-encoding-guard/word-wps三个手写插件
4. word-wps迁移到H盘00-canonical统一分发
5. F盘.codex/AGENTS.md改软链→I盘(避免副本分裂)

避坑: F盘.codex/config.toml对WSL是项目级,对Windows是用户级,WSL勿从/mnt/f/Users/Administrator启动

详情→ /home/simon/.hermes/memories/details/cd-shared-rules-injection-20260725-details.md
