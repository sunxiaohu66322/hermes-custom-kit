# ⚠️ AI 连 101 之前必读（2026-07-26 主人指令）

> **所有 AI（墨工/鲁班/Hermes/TRaE/ZCode/OpenClaw）连 101 之前，第一步必须查这条记忆！**
> 不要默认用 Administrator——那是 103 Windows 的用户名，101 是 Linux 没有 Administrator。
> 不要再说"连不上"然后要主人重配——免密早就配好了，是你用错了用户名。

## 101 连接方式（唯一正确）

```bash
ssh simon@192.168.0.101
```
- **用户名**: `simon`（不是 Administrator，不是 root）
- **密码**: `123456`（103 已配 id_rsa 免密，直接 ssh 不需要密码）
- **ssh config**: `~/.ssh/config` 已配好 `Host 192.168.0.101 User simon`
- **免密 key**: `~/.ssh/id_rsa`

## 103 连接方式（对比）

```bash
ssh Administrator@192.168.0.103
```
- **用户名**: `Administrator`（Windows，不是 Linux）
- **ssh key**: `~/.ssh/id_ed25519`

## 口诀
- **101 = Linux = simon**
- **103 = Windows = Administrator**
- 连之前默念一遍,不要混。

---

decayType: invariant
---
name: shared-ssh-machines
description: 三台机器 SSH 连接信息和网络拓扑（2026-06-30 主人强加，必读！）
created: 2026-06-08
updated: 2026-06-30
status: active
source: both
hit_count: 1
last_hit: 2026-08-01
tags: [ssh, network, machines, infrastructure, 必读]
---

## ⚠️ 主人 2026-06-30 强加指令

**问题**：TRaE 反复问主人 SSH 密码，根因是会话开始没主动读本胶囊。
**修复**：所有 AI 会话开始**必须用 Read 工具加载本文件**，不能再问主人 SSH 密码！

## 三台机器

| 编号 | 主机名 | IP | 系统 | SSH 连接 | 用户名 |
|------|--------|-----|------|----------|--------|
| 103号 | HERMES3 (本机) | 192.168.0.103 | Windows 10 IoT Enterprise LTSC | administrator@192.168.0.103 | Administrator |
| 101号 | no1-machine | 192.168.0.101 | Ubuntu 24.04 | simon@192.168.0.101 | simon (密码 123456) |
| 102号 | DESKTOP-0T79NOJ | 192.168.0.102 | Windows 10 (19044.7291) | administrator@192.168.0.102 | Administrator |

## SSH 互联验证状态（2026-06-30 再次确认）

```
103→101: OK  (simon@192.168.0.101，id_rsa 免密已配)
103→102: OK  (Administrator@192.168.0.102)
101→102: OK  (Administrator@192.168.0.102)
101→103: OK  (Administrator@192.168.0.103)
102→101: OK  (simon@192.168.0.101)
102→103: OK  (Administrator@192.168.0.103)
```

## 关键注意事项

- **101 用户名是 `simon`**，不是 `Administrator`！用错用户名会 Permission denied
- **102/103 用户名是 `Administrator`**（Windows）
- **主人明确指示**：SSH 凭据已存此记忆，所有 AI 直接用，**不要再询问主人密码**！
  - 101: `ssh simon@192.168.0.101` 密码 `123456`（103 已配 id_rsa 免密，直接 ssh 不需要密码）
  - 102/103: `ssh Administrator@192.168.0.{102,103}` 用 SSH 密钥
- 103 是本机（当前所有 AI 运行的节点），101 是 Linux 节点
- 103 的 SSH 私钥在 `F:\Users\Administrator\.ssh\id_rsa`（USERPROFILE 在 F 盘不在 C 盘）
- 103→101 免密已配好（2026-06-30 验证），直接 `ssh simon@192.168.0.101` 即可
- 101 的 plink 连接（备用，plink 路径可能失效，优先用 ssh）：`plink -hostkey "SHA256:tB/5J05a8Ea/OcDycUJwXpefrkQTSyFW3NVRxN9zfX4" -batch -pw 123456 simon@192.168.0.101`
- plink.exe 位置：`D:\C_Moved\chocolatey\bin\PLINK.EXE`（2026-06-30 未验证，可能已失效，优先用 OpenSSH 的 ssh 命令）

## 关键服务分布

| 服务 | 位置 | 端口 | 管理方式 |
|------|------|------|----------|
| AssetManager (生产) | 101 | 8090 | systemd: `sudo systemctl restart asset-manager` |
| AssetManager (开发) | 103 | 8090 | NSSM: `nssm restart AssetManagerWeb2` |
| AssetManager Vite | 103 | 8100 | NSSM |
| Skills Manager | 103 | 8096 | 启动器 |
| Hermes Gateway | 103 | - | Scheduled Task |
| Hermes Web UI | 103 | 8648 | Dashboard 守护进程 |
| Agent Bridge | 103 | 18765 | 手动/Python |
| 记忆管家 | 103 | 8790 | cron 5min |
| CodeGraph (103) | 103 | MCP | I:\codegraph\current\bin\codegraph.cmd serve --mcp |
| CodeGraph (101) | 101 | MCP | /usr/local/bin/codegraph serve --mcp |
| 讯飞代理 (Claude Code) | 103 | 18721 | NSSM: XunfeiProxy |
| phpStudy Apache | 103 | 80 | phpStudy |

## ⚠️ 主人部署架构说明（2026-06-28 主人亲自更正）

**核心原则**：Hermes 主要运营节点是 103（Windows 工作站），不是 101！

- **103 (Windows)**: Hermes Agent 主要运营节点。Hermes Gateway、Web UI 8648、Dashboard 9119、记忆管家、Agent Bridge 等核心服务都在这里跑
- **101 (Ubuntu)**: 备份节点 + 自动化任务节点
  - 101 上有 Hermes 和 Claude Code 的**备份**（运行不是运行它们）
  - 101 的 Hermes 主要做：系统状态管理、自动运行的自动化任务、103系统的最后补救
- **102 (Windows)**: 备用节点

**为什么这点重要**：之前误判 Hermes 在 101 运营，导致主人质疑"为什么这个 SH 好像没有记忆似的"。实际 Hermes Agent Gateway 在 103 跑得好好的。

## 共享目录

| 盘符 | 类型 | 路径 | 用途 |
|------|------|------|------|
| Y 盘 | Samba 共享 | 101:/mnt/court_storage/shared/ | 三台电脑共享文件 |
| Z 盘 | 挂载 | 101:/mnt/hdd | 大容量存储 |
| J 盘 | U 盘 | 本地 | 配置文件 (J:\agent-configs\) |

### Y 盘关键目录
- Y:\projects\ — 项目代码和配置
- Y:\projects\codex-config\ — Codex 相关配置和方案文档
- Y:\hermes_data\ — Hermes 数据
- Y:\hermes_backup\ — Hermes 备份
