---
name: shared-hermes-deployment
description: Hermes Agent 部署架构（主103+备101）和主人具体运营情况
created: 2026-06-28
updated: 2026-06-28
status: active
source: user-correction
tags: [hermes, deployment, architecture, 103, 101, backup]
decayType: invariant
---

## Hermes 部署架构（主人2026-06-28亲自更正）

### 主运营节点：103 (Windows 工作站 192.168.0.103)
- Hermes Gateway（核心服务）
- Hermes Web UI (8648)
- Hermes Dashboard (9119)
- Agent Bridge (18765)
- 记忆管家 (8790)
- Skills Manager (8096)
- AssetManager 开发版 (8090/8100)
- 讯飞代理 (18721)
- phpStudy Apache (80)

### 备份节点：101 (Ubuntu 192.168.0.101)
- Hermes 备份（不运行，只备份）
- Claude Code 备份（不运行，只备份）
- 101 的 Hermes 实际职能：
  1. 系统状态管理
  2. 自动运行的自动化任务
  3. 103 系统的最后补救（应急恢复）

### 主人原话
"Hermes 主要运营的还是在 103 的电脑上。101 上面是有这些 Call Agent 的备份，比如说 Hermes Claude Code 都有备份，其他的没有。101 的 Hermes 和克劳德的 code 只是做一个备份，运行不是运行它们。101 的 Hermes 主要是做一个系统状态管理类似的东西，就是管一些自动运行的自动化任务，然后和最后做 103 系统的系统补救。"

### 避坑
- 不要看到 "hermes systemd inactive" 就判断 Hermes 挂了（101 上服务名不对，实际服务是 hermes-gateway.service）
- 不要把 101 误判为 Hermes 主运营节点
- 主人访问 103:8648 才是 Hermes Web UI，101:8648 是另一个备份实例

### 详情指针
- 三台机器SSH拓扑：memories/shared-ssh-machines.md
- Obsidian数据库位置：G:\Users\Administrator\Documents\BaiduSyncdisk\obsidian
- AI互动库位置：G:\Users\Administrator\Documents\BaiduSyncdisk\obsidian\10-AI互动库
