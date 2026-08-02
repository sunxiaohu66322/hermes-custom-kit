---
name: shared-skill-hub-iron-rule
description: Skill Hub铁律——通用技能/API key/MCP配置必须放Skill Hub统一管理，symlink分发到所有Agent，禁止分散维护
created: 2026-07-30
updated: 2026-07-30
status: active
source: hermes
tags: [iron-rule, skill-hub, sharing, all-agents, mcp, api-keys]
decayType: invariant
---

## [Skill Hub铁律] 通用资源统一管理+symlink分发，禁止分散维护

- 触发: 创建/修改任何 Agent 间可通用的技能/API Key/MCP配置/路由规则时
- 判断: 多个 Agent 都会用到 = 通用资源 → 进 Skill Hub
- 行动: 源文件放 ~/.hermes/skills/（唯一真实源）→ symlink 分发到 CC/Codex/.agents → 登记 ~/.skillsmanage/db.sqlite → API Key 写 .env + 同步各 Agent config。改一处全生效，禁止 copy
- 避坑:
  - ❌ copy多份SKILL.md到各Agent目录 → 改一处其他过期，必须用symlink
  - ❌ 只装Hermes不管CC/Codex → 其他Agent搜不到
  - ❌ API Key只写Hermes .env不同步 → CC/Codex用不了
  - ❌ 新建技能不登记DB → 管理器看不到
- 详情->: shared-search-first-rule.md, search-sources-handbook.md
