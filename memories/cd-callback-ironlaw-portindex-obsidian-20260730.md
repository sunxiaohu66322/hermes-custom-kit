---
name: cd-callback-ironlaw-portindex-obsidian-20260730
description: 端口索引铁律+回调机制铁律+Obsidian档案补全+归档技能9步完善+全Agent分发
created: 2026-07-30
updated: 2026-07-30
status: active
source: codex
tags: [iron-law, callback, port-index, obsidian, archive-skill, sentinel, codegraph]
decayType: derived
---

## 本次会话核心产出

### 1. 两条新铁律写入shared_rules.md
- 第九条「端口即项目索引入口」：端口→项目反查链路、新项目上线四步流程、哨兵9123为权威入口
- 第十条「外派回调铁律」：外派任务必须走回调(8088)、禁止傻等、SessionStart查未处理回调

### 2. 哨兵/api/resolve修复+加固
- Bug1(obsidian_archive恒null)修复：从inventory取obsidian_archive填入
- Bug2(basename误匹配PDD)修复：search_text为空时不匹配、basename≥4字符
- Bug3(9125漏扫)修复：scan_ports_103去掉-p tcp
- alt-host fallback：跨机端口转发(101/103互试)
- inventory端口注册：97→123条，有端口的从11→37

### 3. 8088回调服务加固
- callback-guard.timer每60秒探活+自动重启
- codex-dashboard建CodeGraph索引(12628节点)
- 46条旧回调标记已处理

### 4. Obsidian档案大补全
- 扫描101(68端口)+103(80+端口)全部服务
- 与Obsidian现有档案比对，找出40个缺失
- 新建38个档案(A0496-A0533)
- _项目元信息.json 82→112条

### 5. 归档技能9步完善+全Agent分发
- 原流程4步→新流程9步(新增注册哨兵+写Obsidian+CodeGraph索引)
- 同步到全部8个Agent：Codex(Win/WSL)、CC(Win/WSL)、Hermes、Trae、OpenClaw、ZCode
- shared_rules.md第一节归档铁律更新为9步
- ZCode之前没有技能目录，新建

### 关键路径
- shared_rules.md: /home/simon/.hermes/memories/shared_rules.md
- 哨兵: http://192.168.0.101:9123 (源码/home/simon/.hermes/sentinel-hub-v2/hub_v2.py)
- 回调服务: 8088 codex-dashboard/server.py
- callback-guard: /home/simon/.hermes/scripts/callback_guard.py + timer
- inventory: /home/simon/.hermes/scripts/memory/project_inventory.json
- Obsidian档案: /mnt/g/.../10-AI互动库/02-项目档案/自建资产/

### 避坑
- 哨兵9123跑在101服务器上不是WSL本地，要ssh simon@192.168.0.101操作
- 101和103的inventory文件需要手动scp同步
- Hermes版SKILL.md路径用/mnt/i/.hermes/，其他Agent用/home/simon/.hermes/，不应统一
- SSH到101频繁连接会被限流，间隔>3秒
- 旧哨兵9120已停，哨兵v2服务监控功能失效(独立问题)
