---
name: cd-qiezi-web-vault-20260731
description: 茄子采集器从PySide6桌面GUI改成Flask Web服务端+网页控制台+唤醒桥9213对接+Cookie Vault自动注入+过期提醒
created: 2026-07-31
updated: 2026-07-31
status: active
source: codex
tags: [qiezi, web, flask, wake-bridge, cookie-vault, 9213]
decayType: derived
---

## 茄子采集器 Web 服务端 (2026-07-31)

### 架构
- PySide6桌面GUI → Flask Web服务端 (端口9213)
- 网页控制台: 深色主题, 中文界面
- 唤醒桥: 101:9213 → 103:9213 按需启动
- Cookie Vault: 17530端口自动注入淘宝cookie

### 新建文件 (I:\simonapp\qiezi_tab3_extract\)
- web_server.py — Flask服务端, 12个API路由
- templates/console.html — 网页控制台
- static/console.js — 控制台JS逻辑
- start_web.bat — Windows启动脚本

### API路由
- GET / — 网页控制台
- GET /health — 健康检查
- GET /cookie-status — Cookie状态(调check_cookie_status)
- POST /launch — 启动Chrome+注入Cookie
- POST /collect — 开始采集(后台线程)
- POST /stop — 停止采集
- GET /logs — 最新日志(轮询)
- GET /results — CSV文件列表
- GET /download — 下载CSV
- POST /refresh-vault — 从Cookie Vault刷新
- GET/POST /load-settings, /save-settings — 读写settings.json

### 唤醒桥配置
- 101:9213 → 103:9213
- schtasks: OnDemand_QieziWeb (需管理员注册, 脚本在active/20260731_qiezi_web_vault/src/register_schtasks.ps1)
- 101防火墙: iptables PORT_GUARD链需放行9213 tcp+udp

### Cookie Vault对接 (browser_controller.py改动)
- CookieVaultClient类: 从17530拉cookie
- _inject_vault_cookies(): Chrome启动时自动注入
- is_logged_in(): 双重检查(_m_h5_tk + 登录态cookie)
- check_cookie_status(): 非阻塞状态检查
- refresh_from_vault(): 手动刷新

### 避坑
1. 唤醒桥新端口必须在PORT_GUARD链REJECT规则之前插入ACCEPT, 否则被REJECT
2. iptables-save持久化到/etc/iptables/rules.v4
3. schtasks注册需要管理员权限, 用PowerShell Register-ScheduledTask
4. Flask绑定0.0.0.0不是127.0.0.1, 否则WSL/远程访问不了
5. Cookie Vault服务端也要绑定0.0.0.0(cookie_server.py第390行)
6. _m_h5_tk不是登录cookie, 是访问淘宝页面时动态生成的
