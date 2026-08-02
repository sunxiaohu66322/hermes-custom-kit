---
name: cd-npm-prefix-unify-e-drive-20260726
description: npm prefix是npm装全局CLI启动脚本的目录, 必须与PATH一致. Windows多npm全局目录时prefix和PATH不统一=升级假成功
created: 2026-07-26
decayType: derived
tags: ['npm', 'windows', 'codex', 'claude-code', 'config-unify']
source: Codex
---

## [cd-npm-prefix-unify-e-drive-20260726] Windows端npm升级codex/claude后版本没变: npm prefix配F盘但PATH优先E盘, 两处都装了重复包

- 触发: Windows端npm升级codex/claude后版本没变: npm prefix配F盘但PATH优先E盘, 两处都装了重复包
- 判断: npm prefix是npm装全局CLI启动脚本的目录, 必须与PATH一致. Windows多npm全局目录时prefix和PATH不统一=升级假成功
- 行动: 1)改.npmrc prefix=E:\NodePackages 2)删F盘重复codex/claude 3)清I盘废弃包装脚本
- 避坑: Windows .claude目录(C/F盘)已是junction指向I盘, 不要再做CLAUDE.md软链(会循环). I盘.codex/AGENTS.md和.claude/CLAUDE.md是真实文件, WSL端软链+Win端junction=三端共享
- 详情->: memos:tr_<trace_id>

<!-- 提炼自 2026-07-26 会话。单条<=500字节，超长请拆分或下沉详情层。 -->
