---
name: cc-hermes-link-repartition-20260718
description: "Hermes链路归位—WSL侧独立于cc-switch(墨工15723+辅助小工wsl-v3+portproxy15723),cc-switch代理需GUI开"
created: 2026-07-18
updated: 2026-07-18
status: active
source: claude_code
tags: [hermes, cc-switch, wsl, link, architecture, portproxy, auxiliary]
decayType: decision
---

## Hermes 模型链路归位架构（2026-07-18 主人定）

主人意图：**cc-switch.exe 管所有 Windows 端 Code Agent 的 API + Hermes 主控模型；WSL 管辅助小工 + 子 Agent（鲁班/墨工）**。硬约束：**WSL 侧完全独立于 cc-switch，cc-switch 挂了 WSL 也要能跑**。

### 终态架构

```
Windows 端                              WSL 端(独立,cc-switch挂了也跑)
┌─────────────────────────┐             ┌─────────────────────────────┐
│ cc-switch.exe (15721)   │             │ v3看门狗 dongfeng1-v3 (15722)│
│  ├─ Hermes 主控模型      │             │  ├─ 辅助小工×12(经portproxy) │
│  ├─ Windows CC 二号     │  portproxy  │  ├─ 子Agent鲁班(直连)        │
│  ├─ Windows Codex 二号   │←──15723────│  └─ 讯飞一号(HMAC签名)       │
│  └─ Claude Desktop      │             │ ccswitch-adapter (15723)     │
└─────────────────────────┘             │  └─ 子Agent墨工(responses转) │
                                        └─────────────────────────────┘
```

### 关键改动（已完成）

1. **ccswitch-adapter 挪 15723**：service 加 `Environment=LISTEN_PORT=15723`，停掉 ccswitch-proxy-bridge（WSL 不经 cc-switch）。WSL Codex config.toml base_url 改 15723。
2. **修 ccswitch 超时**：`ccswitch-adapter-proxy.js` 第643行 `proxyReq.setTimeout(15000)` → 300000（5分钟，匹配 v3 抢占窗口400次×1秒）。
3. **辅助小工走 WSL**：config.yaml auxiliary 12个 + software_factory roles 全 `custom:dongfeng2` → `custom:wsl-v3`。加 `wsl-v3` provider：`base_url=http://127.0.0.1:15723`。
4. **Windows portproxy**：`netsh portproxy add v4tov4 listenport=15723 listenaddress=127.0.0.1 connectport=15722 connectaddress=<WSL_IP>` + 防火墙规则 `WSL-v3-access`（允许 WSL 子网172.30/16 入站15722/15723）。**没防火墙规则 portproxy POST 会超时**。
5. **主推理改 wsl-v3**：原 `custom:讯飞1#xopglm52` 直连讯飞 403（key 需 HMAC 签名 Hermes 不会），改走 wsl-v3（v3 会签名）。**临时方案，cc-switch 开了改走 cc-switch**。

### 关键坑

- **讯飞 key 直连 403**：讯飞 appid:secret 格式需 HMAC 签名，Hermes 用 x-api-key 发原始 key → `HMAC secret key does not match` / `authorization failed`。只有 v3 会做签名。所以任何"直连讯飞"的 provider 都会 403，必须经 v3 或 cc-switch。
- **WSL→Windows portproxy POST 超时根因=防火墙**：netsh portproxy 建了但没防火墙规则时，Windows 访问 WSL IP 的 15722 被 Windows 防火墙拦（health GET 有时能通是缓存/不同路径）。必须加 `New-NetFirewallRule -Direction Inbound -RemoteAddress 172.30.0.0/16 -LocalPort 15722,15723`。
- **portproxy 目标 WSL IP 会变**：WSL 重启后 IP 变，portproxy 的 connectaddress 失效。待加自动刷新（已有 IP report timer 每2分钟写 ~/.wsl-ip-info，需加 Windows 任务计划读它刷 portproxy）。
- **cc-switch.exe 代理监听不开**：进程起(PID, GUI显示)但15721不监听，代理需 GUI 交互点开关或改 db proxy_enabled。记忆铁律：WSL 跨 NTFS 改 cc-switch.db 必 disk I/O error，Windows 端又无 sqlite3。**必须主人在 GUI 开代理**。

### 容灾验证（cc-switch 没起时，2026-07-18 通过）

- v3 + ccswitch-adapter(15723) + memory-hub 全 active
- WSL 墨工主力 13秒返回（经15723→v3→讯飞）
- Hermes 辅助小工链路（Windows portproxy 15723→v3）通

主人硬约束满足：cc-switch 挂了 WSL 侧独立运行。

### 待办（等主人开 cc-switch 代理）

- P2: cc-switch 配 hermes/claude/codex/claude-desktop 四 app 的讯飞 provider + failover
- P3: Hermes 主推理 wsl-v3 → cc-switch(15721)
- P4: Windows CC 二号 base_url → 15721
- P5: Windows Codex 二号 → 15721（注意 wire_api=chat，记忆 cc-switch-failover-fix 教训）
- portproxy 自动刷新脚本

### 相关
- [[cc-switch-failover-fix]] cc-switch 绑不上端口/db改动风险
- [[cc-wsl-adapter-v3-grab-reconnect]] v3 抢占重连
- [[cc-codex-cli-400-websearch-tool-fix]] ccswitch 工具转换 bug
- [[wsl-localhost-forward-unstable]] WSL 网络不稳
