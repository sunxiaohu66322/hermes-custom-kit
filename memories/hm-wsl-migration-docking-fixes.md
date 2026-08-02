---
name: wsl-migration-docking-fixes
description: WSL Hermes迁移后4个断点修复 — delegation环境变量/memtensor符号链接/embedding端点/cron路径
created: 2026-07-29
tags: [wsl, hermes, migration, delegation, memtensor, embedding]
decayType: decision
---

# WSL Hermes 迁移对接修复

## 触发条件
WSL Hermes 从 Windows 迁移后，delegation/memtensor/embedding/cron 4个断点导致 AI 软件工厂无法正常工作。

## 判断依据
- delegate_task 派发失败 → 检查 config.yaml delegation 段引用的环境变量是否被注释
- memory provider 不加载 → 检查 plugins/memtensor/ 是否有 __init__.py (符号链接)
- embedding 报错 → WSL 无法访问 localhost:11434，需改为 192.168.0.103:11434
- cron 任务不执行 → 路径仍指向 /mnt/i 而非 /home/simon/.hermes/

## 修复步骤
1. delegation config: provider: custom → provider: custom:wsl-v3, 删除 base_url/api_key 引用环境变量
2. memtensor: ln -sf memos-local-plugin/adapters/hermes/memos_provider/__init__.py plugins/memtensor/__init__.py
3. memos-plugin config.yaml: embedding.endpoint localhost:11434 → 192.168.0.103:11434
4. decay_scan_cron.sh + crontab + memory-maintenance.service: /mnt/i/.hermes/ → /home/simon/.hermes/

## 避坑
- memtensor provider 代码不在 plugins/memtensor/ 下，在 memos-local-plugin/adapters/hermes/memos_provider/ 里
- WSL 端不跑 Ollama，用 Windows 端 192.168.0.103:11434 远程访问
- phoenix-full 保持禁用是正确的，memos-local-plugin 已接管记忆功能
- .wslconfig BOM 不影响 WSL2 识别，但路径里的 /mnt/i 在 WSL 内等同 /home/simon/.hermes/
- install.sh 的 "Linking memtensor provider" 步骤创建符号链接，WSL迁移后丢失需重建

## 详情指针
- 会话存档: shared-session-archive.md (2026-07-29 条目)
- 任务日志: F:\Users\Administrator\Desktop\对话任务日志\对话任务日志_20260729_053843.md
