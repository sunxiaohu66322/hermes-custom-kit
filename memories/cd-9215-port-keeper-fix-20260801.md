---
name: cd-9215-port-keeper-fix-20260801
description: 9215端口(XMind设计稿浏览)加入101哨兵保活+修复3个根因(screen持久化/portproxy/HTTP检查)
created: 2026-08-01
status: active
source: codex
tags: [port-keeper, 9215, wsl2, screen, portproxy, sentinel]
decayType: derived
---

## 背景
主人要求把 http://127.0.0.1:9215 加入101哨兵系统的饱和保活端口。
9215 = XMind设计稿浏览服务,跑在103的WSL2里,Python http.server单文件。

## 发现
9215已经在config_v2.yaml的port_keeper.watch_list里(之前已加),但保活一直失败。
日志显示每10分钟检测→重启→失败,循环了一下午。

## 3个根因及修复

### 根因1: server.py绑定127.0.0.1
- `ThreadingHTTPServer(("127.0.0.1", PORT), Handler)` → 外部无法访问
- 修复: 改为 `("0.0.0.0", PORT)`
- 注意: WSL2的wslrelay仍只转发到Windows的127.0.0.1,需配合portproxy

### 根因2: restart_cmd用PowerShell Start-Process包装
- 原配置: `powershell -NoProfile -Command "Start-Process -FilePath wsl.exe -ArgumentList '-d','Ubuntu','--','bash','...'"` 
- SSH到103的cmd.exe执行时,单引号在cmd里不被识别为字符串分隔符
- PowerShell收到的ArgumentList被截断 → wsl.exe参数错误 → 启动失败
- 修复: 改为直接命令 `wsl.exe -d Ubuntu -- bash /mnt/j/.../start.sh`

### 根因3: WSL2进程不持久 + portproxy指向127.0.0.1
- wsl.exe通过SSH执行后,WSL进程随SSH会话结束被杀(即使用了setsid+disown)
- portproxy `0.0.0.0:9215 → 127.0.0.1:9215` 与WSL2的wslrelay冲突(都绑127.0.0.1:9215)
- 修复:
  1. start.sh改用 `screen -dmS xmind_9215` 启动,进程在screen里持久运行
  2. start.sh启动后自动获取WSL2 IP(`hostname -I`),更新portproxy指向WSL2内部IP
  3. portproxy: `0.0.0.0:9215 → 172.30.x.x:9215`(WSL2 IP,每次启动自动更新)

## check_method改进
- 原配置: `check_method: netstat` — portproxy的监听被netstat检测到,即使WSL服务挂了也显示"ok"
- 修复: 改为 `check_method: http` + `check_url: http://192.168.0.103:9215/` — 真正检测服务响应

## 最终配置 (101: /home/simon/.hermes/sentinel-hub-v2/config_v2.yaml)
```yaml
- id: xmind_design_gallery
  name: XMind 设计稿浏览 9215
  port: 9215
  check_method: http
  check_url: http://192.168.0.103:9215/
  restart_cmd: wsl.exe -d Ubuntu -- bash /mnt/j/SimonApp/AI-Workspace/active/20260801_xmind_design_gallery/start.sh
  wait_sec: 8
  cooldown: 600
  enabled: true
```

## 修改的文件
1. 103 WSL: /mnt/j/SimonApp/AI-Workspace/active/20260801_xmind_design_gallery/server.py — 绑定0.0.0.0
2. 103 WSL: /mnt/j/SimonApp/AI-Workspace/active/20260801_xmind_design_gallery/start.sh — screen+portproxy自动更新
3. 101: /home/simon/.hermes/sentinel-hub-v2/config_v2.yaml — check_method=http + restart_cmd改直wsl.exe
4. 103 Windows: netsh portproxy 9215规则(由start.sh自动管理)

## 验证
- 杀掉9215进程 → port_keeper 10分钟内自动检测 → 执行restart_cmd → ✅ 重启成功
- 从101 curl http://192.168.0.103:9215/ → 200
- port_keeper日志: `[保活] ✅ XMind 设计稿浏览 9215 (:9215) 重启成功`

## 避坑
- WSL2端口默认只转发到Windows的127.0.0.1,外部不可访问,必须用portproxy
- portproxy不能指向127.0.0.1(与wslrelay冲突),必须指向WSL2内部IP(172.30.x.x)
- WSL2 IP重启会变,start.sh里每次启动都更新portproxy
- screen是WSL2里保持进程持久运行的最佳方式(setsid+disown不够)
- check_method=netstat会被portproxy欺骗,必须用http
