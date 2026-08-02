---
name: cd-wake-bridge-port-expansion-20260720
description: Wake-Bridge唤醒桥：8端口按需启动反向代理+SSH保活+哨兵监控+开机启动审计
created: 2026-07-20
updated: 2026-07-22
status: active
source: codex
tags: [wake-bridge, port, iptables, ssh, on-demand, infrastructure]
decayType: derived
---

## 定位

唤醒桥是 101 的核心基础设施组件（和 PORT_GUARD 防火墙、哨兵监控同级），不是项目、不是 CLA、不是 hook。
- 单文件 Python(182行) + yaml 配置
- systemd 服务(wake-bridge.service, Restart=always)
- 哨兵监控(5端口探活 + 自动重启)
- SSH 保活(60秒自检 mux 连接)

## 路径

| 项目 | 路径 |
|------|------|
| 源码 | `/home/simon/wake-bridge/wake_bridge.py` |
| 配置 | `/home/simon/wake-bridge/wake_bridge.yaml` |
| systemd | `/etc/systemd/system/wake-bridge.service` |
| 日志 | `/home/simon/wake-bridge/wake_bridge.log` |
| 哨兵DB | `/mnt/court_storage/migrated-from-root/hermes/sentinel-hub-v2/monitor.db` |

## 端口映射

| 101入口 | 103目标 | 服务 | 拉起命令 |
|---------|---------|------|---------|
| 9201 | 5556 | DownloadMover | schtasks /run /tn DownloadMover5556 |
| 9202 | 8090 | Filebrowser | schtasks /run /tn FilebrowserAutoStart |
| 9203 | 8096 | SkillsManager | sc start SkillsManagerLauncher |
| 9205 | 8648 | Hermes WebUI | schtasks /run /tn HermesWebUI-Watchdog |
| 9206 | 9125 | 任务流水线 | schtasks /run /tn OnDemand_TaskPipeline |
| 9207 | 8643 | Hermes API | schtasks /run /tn Hermes_Gateway |
| 9208 | 8766 | AI-RPA | schtasks /run /tn AI-RPA-Recorder-AutoStart |
| 9209 | 9126 | 任务树WS | schtasks /run /tn OnDemand_TaskTreeViewer |

## 工作机制

1. 主人访问 101 的 entry_port
2. 桥探活 103 对应端口（HTTP GET health_path）
3. 不活 → SSH 到 103 执行 schtasks/sc start 拉起
4. 等待 startup_timeout 秒，期间持续探活
5. 活了 → 转发 HTTP 请求到 103
6. 不活 → 返回 503

## 三层保障

1. **systemd Restart=always** — 进程崩溃 5 秒自动重启
2. **哨兵监控** — 5 个关键端口(9201/9202/9205/9207/9208)在 monitor.db 注册，探活失败自动 `systemctl restart wake-bridge`
3. **SSH 保活** — 每 60 秒 `ssh -O check` 检测 mux 连接，断了自动重建

## 2026-07-22 修复：SSH 公钥丢失导致全部服务拉不起

### 根因
101 的 ed25519 公钥（`SYSTEM@HERMES3`, SHA256:0imZQijNAtoWypo926VAkifJLCFIGvuGzM1rXEInP7A）不在 103 的 `C:\ProgramData\ssh\administrators_authorized_keys` 里。
wake_bridge 通过 SSH 到 103 执行 schtasks 拉起服务，SSH 认证失败 → 所有 8 个端口返回 503。
另外 DownloadMover(5556) 进程卡死（30+ CLOSE_WAIT 连接），接受 TCP 但不响应 HTTP。

### 修复步骤
1. 把 101 的 ed25519 公钥追加到 103 的 `C:\ProgramData\ssh\administrators_authorized_keys`
2. `icacls /reset` + `icacls /grant Administrators:F SYSTEM:F` 修复文件权限
3. 重启 103 的 OpenSSH Server (`net stop/start sshd`)
4. 从 101 `systemctl restart wake-bridge`
5. 杀掉卡死的 DownloadMover 进程(PID 10312)，wake_bridge 自动重新拉起

### 修复后状态
| 101端口 | 服务 | HTTP | 说明 |
|---------|------|------|------|
| 9201 | DownloadMover | 200 | 杀掉卡死进程后自动拉起 |
| 9202 | Filebrowser | 200 | 正常 |
| 9203 | SkillsManager | FAIL | NSSM 服务自身崩溃(1066)，独立bug |
| 9205 | Hermes WebUI | 200 | 正常 |
| 9206 | 任务流水线 | 200 | 正常 |
| 9207 | Hermes API | 404 | 根路径404正常 |
| 9208 | AI-RPA | 200 | 正常 |
| 9209 | 任务树WS | 404 | WebSocket端口404正常 |

## 2026-07-22 三项加固

1. **独立目录**: 从 asset-manager-v2/monitor/ 搬到 /home/simon/wake-bridge/（不再依赖资产管理器）
2. **哨兵监控**: monitor.db 注册 5 个关键端口，探活失败自动 systemctl restart wake-bridge
3. **SSH 保活**: wake_bridge.py 新增 ssh_keepalive() 线程，每 60 秒检测 SSH mux，断了自动重建

## 2026-07-22 103 开机启动项审计

### 修复的 NSSM 服务
| 服务 | 问题 | 修复 |
|------|------|------|
| HermesWebUI (8648) | Manual 误改 | → Auto |
| HermesMcpBridge | Manual 误改 + AppDirectory H:盘不存在 | → Auto + 改 I:\.hermes\mcp-bridge |
| HermesImageServer | Application 参数缺失 | → 补 python.exe |
| XunfeiProxy (18721) | Application 参数缺失 | → 补 python.exe |
| AssetManagerWeb2 (8090) | Application 参数缺失 | → 补 python.exe |
| DouyinMCP | Application + AppParameters 缺失 | → 补 python.exe + douyin_mcp_server.py |
| SimonVaultMonitor | Application 参数缺失 | → 补 powershell.exe |
| SkillsManagerLauncher (8096) | AppDirectory 乱码(UTF-8被GBK读) | → 修复为 资产管理 |

### 其他
| 项目 | 操作 |
|------|------|
| SSHGuardian + Watchdog | 被禁 → 恢复 |
| Steam | 注册表 Run 删除（不开机启动） |
| Ditto | 加入 Startup 文件夹（恢复开机启动） |

## 避坑

- 103 的 sshd_config 有 `Match Group administrators` → 管理员用户只看 `administrators_authorized_keys`，不看 `~/.ssh/authorized_keys`
- 修改 authorized_keys 后必须 `icacls /reset` 重置权限，否则 sshd 因权限过宽拒绝读取
- 改完要重启 sshd：`net stop sshd && net start sshd`
- DownloadMover 长时间运行会积累 CLOSE_WAIT 连接卡死，需要定期重启
- SSH 从 101 到 103 用的是 ed25519 密钥(`~/.ssh/id_ed25519`)，不是 RSA
- wake_bridge 是 systemd 服务，kill 进程会被自动重启，必须用 `systemctl restart`
- PORT_GUARD 白名单可能遗漏旧端口(9201-9203)，sync 前先检查 ports.json
- 9201-9203 从 101 本机能访问(lo 不走 PORT_GUARD)，从外部被 REJECT，别被本机测试误导
- Skills Manager 是 NSSM 服务不是计划任务，用 `sc start` 不是 `schtasks /run`
- 绑定 127.0.0.1 的服务(8765/18765/8088)不能做 wake_bridge，转发会失败
- 9126 是 WebSocket 端口，HTTP 探活返回 404 正常
- 8643 根路径返回 404 正常(API server 无根路由)
- 101 上有3个 ports.json，只有 `/home/simon/SimonApp/port-registry/ports.json` 是权威文件
- 改 iptables 白名单不能只改规则，必须改 ports.json，否则5分钟被清
- port-guard-sync.timer 每5分钟重建一次白名单

## 不适合做 wake_bridge 的服务

- 8765(光盾总控): 绑定 127.0.0.1
- 18765(agent-bridge): 绑定 127.0.0.1
- 8088(Codex Dashboard): WSL wslrelay 转发，非标准
- 8642(Hermes health): 内部健康检查

## 2026-07-24 修复：8090 再次被 AssetManager 抢占 + SkillsManager 8096 路径修复

### 8090 端口冲突（第三次了）

AssetManager（NSSM AssetManagerWeb2, PID 7568）和 filebrowser proxy.py（PID 10908）同时 bind 0.0.0.0:8090。
Windows SO_REUSEADDR 允许多进程 bind 同一端口，先到先得。AssetManager 作为 NSSM 服务（session 0）先启动抢到请求。
filebrowser 的 /files/ /api/resources/ 路由全部 404。

修复：
1. `sc stop AssetManagerWeb2`
2. `sc config AssetManagerWeb2 start= demand`（改成手动，防止开机又抢）
3. `schtasks /run /tn FilebrowserAutoStart` 重启 filebrowser

### SkillsManager 8096 NSSM 配置修复

NSSM AppDirectory 又是乱码（UTF-8 被 GBK 读），且 AppParameters 指向不存在的 `D:\SimonApp\core\资产管理\skills_manager_launcher.py`。
正确路径：`I:\skill-hub-manager\launcher\skills_manager_launcher.py`，AppDirectory: `I:\skill-hub-manager\launcher`

修复：
```
nssm set SkillsManagerLauncher AppDirectory "I:\skill-hub-manager\launcher"
nssm set SkillsManagerLauncher AppParameters "I:\skill-hub-manager\launcher\skills_manager_launcher.py"
nssm set SkillsManagerLauncher AppStdout "I:\skill-hub-manager\launcher\launcher.log"
nssm set SkillsManagerLauncher AppStderr "I:\skill-hub-manager\launcher\launcher.log"
nssm restart SkillsManagerLauncher
```

### 修复后全端口状态
| 101端口 | 服务 | 状态 |
|---------|------|------|
| 9201 | DownloadMover | 200 |
| 9202 | Filebrowser | 200 |
| 9203 | SkillsManager | 200（已修复） |
| 9205 | Hermes WebUI | 200 |
| 9206 | 任务流水线 | 200 |
| 9207 | Hermes API | 404（正常） |
| 9208 | AI-RPA | 200 |
| 9209 | 任务树WS | 404（正常） |

### 端口管理器根因

端口管理器(18801)只扫 101 本机（`ss -H -tulnp`），103 端口完全不探活。WINDOWS_PORTS 是静态字典不自动更新。
8090 在 ports.json 注册为 101 的 "Gemini Proxy"（host: linux），和 103 的 filebrowser 混淆。
已写交接文档给鲁班：`/mnt/j/SimonApp/AI-Workspace/active/20260724_端口管理器103探活盲区/README.md`

## 2026-07-24 修复：8090端口冲突 + SkillsManager 8096 路径错误

### 8090 端口冲突（同 07-18 问题重演）
- AssetManager（NSSM AssetManagerWeb2, PID 7568, session 0）和 filebrowser proxy.py（PID 10908, session 1）同时 bind 0.0.0.0:8090
- AssetManager 抢到所有请求，filebrowser 的 /files/ /api/resources/ 全 404
- 修复：`sc stop AssetManagerWeb2` + `sc config AssetManagerWeb2 start= demand` + `schtasks /run /tn FilebrowserAutoStart`
- **根因：端口管理器(18801)不扫103端口，检测不到冲突** → 交接鲁班改造

### SkillsManager 8096 路径错误
- NSSM AppParameters 指向 `D:\SimonApp\core\资产管理\skills_manager_launcher.py`（不存在）
- 正确路径：`I:\skill-hub-manager\launcher\skills_manager_launcher.py`
- NSSM AppDirectory 乱码（`璧勪骇绠＄悊` = 资产管理 UTF-8 被 GBK 读）→ 修复为 `I:\skill-hub-manager\launcher`
- 修复后 8096 返回 200，内置看门狗正常拉起 skill-hub-manager.exe

### 端口管理器根因
详见交接文档：`/mnt/j/SimonApp/AI-Workspace/active/20260724_端口管理器103探活盲区/README.md`
和记忆胶囊：`cd-port-manager-103-blind-spot-20260724.md`

### 修复后全部端口状态
| 101端口 | 服务 | 状态 |
|---------|------|------|
| 9201 | DownloadMover | 200 |
| 9202 | Filebrowser | 200 |
| 9203 | SkillsManager | 200 |
| 9205 | Hermes WebUI | 200 |
| 9206 | 任务流水线 | 200 |
| 9207 | Hermes API | 404(正常) |
| 9208 | AI-RPA | 200 |
| 9209 | 任务树WS | 404(正常) |
