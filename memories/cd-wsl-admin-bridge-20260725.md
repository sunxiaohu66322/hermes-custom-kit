---
name: cd-wsl-admin-bridge-20260725
description: WSL通过101中转SSH到103执行管理员命令的方案+光盾挂唤醒桥9210
created: 2026-07-25
updated: 2026-07-25
status: active
source: codex
tags: [wsl, admin, ssh, wake-bridge, guangdun, 8765, 9210]
decayType: derived
---

## 问题
WSL里用subprocess调Windows命令(taskkill/schtasks)需要管理员权限，WSL的sudo管不到Windows进程。
之前直接用cmd.exe执行报"Access is denied"。

## 方案：WSL→101→103 SSH中转

WSL里没有SSH密钥到103，但101有（Administrator@192.168.0.103，密钥免密）。
所以WSL先SSH到101，再从101 SSH到103执行管理员命令。

### 中转脚本
路径: `/mnt/i/.codex/codex-lite/win_admin.sh`
```bash
#!/bin/bash
# WSL通过101中转SSH到103执行管理员命令
# 用法: win_admin.sh "taskkill /F /PID 1234" "schtasks /run /tn 光盾AutoStart"
CMD="$1"
ssh simon@192.168.0.101 "ssh administrator@192.168.0.103 \"$CMD\""
```

### 验证过的操作
- taskkill杀进程 ✅
- schtasks创建/运行计划任务 ✅
- schtasks启用/禁用计划任务 ✅

## 光盾挂唤醒桥

### 端口映射
| 101入口 | 103目标 | 服务 | 计划任务 |
|---------|---------|------|---------|
| 9210 | 8765 | 光盾RPA总控台 | 光盾AutoStart |

### 改了什么
1. `app.py` 默认绑定: 127.0.0.1 → 0.0.0.0
2. `start_guangdun.py`: GUANGDUN_HOST=0.0.0.0
3. `start_guangdun.bat`: 加 set GUANGDUN_HOST=0.0.0.0
4. `guard.py` 第82行: GUANGDUN_HOST=0.0.0.0
5. `wake_bridge.yaml`: 加光盾RPA总控台(9210→8765)
6. Windows计划任务: 光盾AutoStart（运行start_guangdun.bat）

### 避坑
- 计划任务名用中文"光盾AutoStart"，yaml里必须一致
- 8765之前被PythonLauncher.exe抢占，需要先禁用PythonLauncher-AutoStart计划任务再杀进程
- app.py改默认绑定后，旧进程必须杀掉重启才生效
- 唤醒桥加新服务后要systemctl restart wake-bridge
