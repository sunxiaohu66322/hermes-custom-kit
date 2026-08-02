---
name: cd-callback-iron-law-20260730
description: 外派回调铁律写入shared_rules.md第十条+8088保活三层保障+CodeGraph索引+哨兵端口索引体系第九条
created: 2026-07-30
updated: 2026-07-30
status: active
source: codex
tags: [callback, iron-law, wake-bridge, sentinel, codegraph, 8088, port-index]
decayType: derived
---

## 本次完成

### 1. shared_rules.md 第九条 — 端口即项目索引入口
- 端口→项目反查链路写入铁律
- 新项目上线四步流程（起端口→录入inventory→建CodeGraph→Obsidian归档）
- 哨兵9123 /api/resolve 为权威反查入口

### 2. shared_rules.md 第十条 — 外派回调铁律
- 外派任务必须走回调机制，禁止裸等
- cc-dispatch.sh --bg（后台+回调）vs dispatch_to_luban.py（同步，仅<2分钟任务）
- 回调链路：CC Stop hook → agent-callback-hook.py → POST 8088 → SQLite
- Codex续接：SessionStart时 GET 8088 未处理回调
- 8088保活三层：systemd Restart=always + callback-guard.timer 60秒探活 + 哨兵监控

### 3. 8088回调服务加固
- callback_guard.py + callback-guard.timer（每60秒探活8088，挂了自动systemctl restart）
- 路径：/home/simon/.hermes/scripts/callback_guard.py
- 46条历史未处理回调已批量标记为已处理

### 4. CodeGraph索引
- codex-dashboard (8088回调服务) 建了 .codegraph 索引
- 12628节点，12.9MB
- 路径：/mnt/g/Users/Administrator/Desktop/14-脚本与代码/codex-dashboard/.codegraph/

### 5. 哨兵hub_v2.py代码修复（鲁班完成，未重启）
- Bug1修：obsidian_archive 从inventory取值（不再恒null）
- Bug2修：search_text为空时不做模糊匹配（不再误匹配PDD采集）
- Bug3修：scan_ports_103去掉-p tcp（修复9125等端口漏扫）
- 新增字段：tech_stack, status, codegraph_db_path
- 新增hostport_to_project精确反查表
- ⚠️ 哨兵进程跑在WSL外（可能是Hermes gateway启动），代码改了但运行中进程加载的是旧代码

## 遗留问题
- 哨兵进程重启：运行中的哨兵跑旧代码，需要找到启动方式后重启才能加载修复
- 哨兵进程定位：WSL里ss/ps/fuser都找不到9123监听进程，但API可访问，可能是WSL2端口转发到Windows侧的Python进程
- 旧哨兵9120已停：哨兵v2代理9120做服务监控，9120停了导致服务监控页面失效
