---
decayType: derived
---
status: active
source: codex
tags: [port-manager, 18801, 103, blind-spot, architecture-defect, port-conflict, 8090]
---

# 端口管理器(18801)架构缺陷：103 端口盲区

## 触发
2026-07-24 主人发现 http://192.168.0.103:8090/files/ 返回 404

## 根因
端口管理器(101:18801)存在**架构级盲区**：只监控101本机端口，不监控103端口

### 缺陷详情
1. **探活只扫101本机**：`refreshAllPorts()` 调用 `ss -H -tulnp` 只读 `/proc/net/tcp`（101本机），不探活103
2. **103端口是静态手动维护**：`WINDOWS_PORTS` 对象写死在 server.js 里，不自动探活、不检测冲突
3. **8090注册信息错误**：101的`PORT_META[8090]` = "Gemini Proxy"（scope:服务器=101本机），103的`WINDOWS_PORTS`里根本没有8090条目
4. **drift检测只管101**：drift检测发现的是101上未登记端口，对103上的端口冲突完全无感知
5. **PORT_GUARD防火墙只管101**：iptables规则只作用在101上，103没有防火墙保护

### 为什么8090反复出问题
- 103的8090上filebrowser(proxy.py)和AssetManager(app.py)都能bind同一端口
- Windows的SO_REUSEADDR让两个进程都LISTEN，先到先得
- AssetManager是NSSM服务(session 0)开机自启，filebrowser是schtasks(session 1)后启动
- 端口管理器看不到103的端口冲突，不会告警，不会阻止

## 修复
1. `sc stop AssetManagerWeb2` + `sc config AssetManagerWeb2 start= demand`（手动启动防止开机抢占）
2. `schtasks /run /tn FilebrowserAutoStart` 重新拉起filebrowser
3. 验证 8090/files/ 8090/api/resources/ 返回200

## 附带修复
- SkillsManagerLauncher(8096) NSSM的AppDirectory又是乱码(UTF-8被GBK读)→修复为`D:\SimonApp\core\资产管理`
- 但skills_manager_launcher.py文件不在该目录→需要进一步查找正确路径（独立老bug）

## 架构修复建议（未实施，需主人决策）
1. **103端口探活**：在refreshAllPorts中增加对103关键端口的HTTP探活
2. **103端口注册**：把103的端口(8090/8096/5556/8648/8643/9125/9126/8766)注册到ports.json，标记host=windows-103
3. **端口冲突检测**：对103端口做HTTP内容校验（不只看状态码，还要验证返回内容是否符合预期服务）
4. **AssetManagerWeb2永久禁用**：改start=disabled，彻底防止它抢占8090

## 避坑
- 端口管理器(18801)的"全部端口"视图只反映101，不能代表103的状态
- 103上的端口冲突只能通过直连探活发现，端口管理器帮不了
- WINDOWS_PORTS是写死的静态配置，不会自动更新
- NSSM的AppDirectory包含中文路径时，通过SSH设置会被编码损坏，必须用base64传PowerShell脚本

## 2026-07-24 鲁班完成改造 + 墨工收尾验证

### 鲁班完成
- server.js 加 103 远程 HTTP 探活（8 端口：8090/5556/8096/8648/9125/8643/8766/9126）
- 8090 内容冲突检测（检测 "资产管理器/assetmanager" 关键词 → conflictDetected=true + notifyHermes）
- 修复 >4KB 响应挂死的致命 bug（/ports 30s 超时 → 0.5s）
- git commit 2fff68d，+168/-3 行
- 服务两轮 5 分钟刷新稳定

### 墨工收尾
- ports.json 脏数据清理：删 3 条重复（8090/8096/8648 老条目），25 条 host=? 补 host=103
- 最终 ports.json：72 条（linux=35, 103=34, windows=1, ?=2）
- 唤醒桥 Broken pipe 日志降噪（_forward 捕获 BrokenPipeError）
- wake_bridge 重启后零 Broken pipe
- 交接文档更新：/mnt/j/SimonApp/AI-Workspace/active/20260724_端口管理器103探活盲区/README.md

### 最终状态
- 唤醒桥 8 端口全绿
- 端口管理器 /ports 响应 0.24s
- 103 的 8 个唤醒桥目标端口全部 remoteProbe 探活成功
- drift=0, conflict=0
- 下次 8090 被抢占会在 5 分钟内告警
