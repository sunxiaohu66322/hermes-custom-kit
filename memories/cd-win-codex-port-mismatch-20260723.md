---
name: cd-win-codex-port-mismatch
description: Windows Codex Desktop读F盘.codex不读D盘,F盘config.toml必须有完整model_provider配置
created: 2026-07-23
updated: 2026-07-24
decayType: invariant
tags: ['codex', 'ccswitch', 'port-mismatch', 'config-sync', 'dual-track', 'multi-disk']
source: codex
---

## [cd-win-codex-port-mismatch] Windows Codex 401: F盘config.toml缺base_url导致请求打到api.openai.com

- 触发: Win Codex Desktop报401(Incorrect API key API_KEY_REDACTED), 请求打到api.openai.com而非CC Switch
- 判断: Codex Desktop运行在F盘,只读F:\Users\Administrator\.codex\config.toml,不读D盘用户级. 7/23把model_provider移到D盘→F盘缺base_url→默认走OpenAI→讯飞key被直发→401
- 行动: F盘config.toml补回model_provider+base_url=127.0.0.1:15723; auth.json改回sk-codeproxy假key; 拷gpt5.5-unrestricted.md到F盘
- 避坑: Codex Desktop不跨盘读配置! 每个运行目录的.codex/必须自包含完整配置. Claude Desktop指向15724但无进程监听(待查). responses_url替换无必要(Claude Code用Anthropic协议,Codex已走CC Switch)
- 详情->: memos:tr_codex_401_fix_20260724
