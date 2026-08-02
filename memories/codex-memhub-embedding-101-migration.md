---
name: codex-memhub-embedding-101-migration
description: 记忆管家embedding端点从103迁移到101的调查结论——101上Ollama早装好了，只改了config
created: 2026-08-01
updated: 2026-08-01
status: active
source: codex
tags: [memhub, embedding, ollama, 101, migration, investigate]
decayType: invariant
---

## [memhub-embedding-101] 记忆管家embedding端点从103迁到101

- 触发: 有人改了记忆管家embedding配置，需确认是否属实+101能否扛住
- 判断: 101上Ollama 3月31日就装了(不是新装)，那个AI只改了config.yaml
- 行动: 查`/home/simon/.hermes/memory-hub/config.yaml`看embedding.endpoint和model
- 避坑:
  - ❌ 以为101没装Ollama → 实际装了4个月了
  - ❌ 以为数据库被重建 → 实际是同一个db持续写入(7月14日创建)
  - ❌ 担心Ollama拖垮101 → nomic-embed-text只占322MB内存
- 详情->: shared-session-archive.md 2026-08-01条目

### 关键数据
- 101 Ollama: `/usr/local/bin/ollama` v0.19.0, systemd服务, User=ollama
- 模型路径: `/usr/share/ollama/.ollama/models/` (901MB, 2个模型)
- config改动: `103:11434` → `localhost:11434`, `shaw/dmeta-embedding-zh` → `nomic-embed-text`
- 数据库: `/mnt/court_storage/hermes_data/hub_turns.db` 1.8GB, 374,795 turns, 99.91% embedded
- 101资源: 15.5GB RAM可用9.6GB, Ollama RSS 322MB, hub_api.py RSS 3.5GB(真正的内存大户)
- 103 Ollama: 仅剩qwen2.5:3b, 嵌入模型已清理
