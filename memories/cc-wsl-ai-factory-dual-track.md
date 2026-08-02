---
name: cc-wsl-ai-factory-dual-track
description: Hermes路由双轨改造—codex-lane非provider+双链改点+4坑
created: 2026-07-14
updated: 2026-07-14
status: active
source: claude_code
tags: [hermes, wsl, dual-track, codex-lane, routing, acp]
decayType: decision
---

## [dual-track] Hermes 路由双轨改造

触发：WSL原生Agent装好后，改Hermes路由调WSL版非Windows版。
判断：codex-lane/claude-lane不是runtime provider（.py 0匹配），是语义标签。Codex入口=SKILL.md文本，Claude入口=config.yaml acp_command。不动Python源码。
行动：链A改SKILL.md codex路径→WSL原生；链B改config.yaml acp_command=claude→wsl.exe。Windows兜底注释保留。
避坑：1.which codex→/mnt挂载版，/usr/local/bin软链+~/.profile硬化；2.claude--print必带--output-format否则卡stdin；3.WSL claude首次跑报workspace未信任→~/.claude.json设hasTrustDialogAccepted；4.npm globalconfig读Windows路径→NPM_CONFIG_PREFIX覆盖。
验证：verify-wsl-migration.sh 24/24全绿。
详情：R1+R2+R7文档 in I:\simonapp2\wsl-ai-factory-migration\
