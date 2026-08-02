---
name: cd-qiezi-web-vault-wakebridge-20260731
description: 茄子采集器从桌面GUI改Web服务+对接Cookie Vault+唤醒桥9213注册+101防火墙port-guard-sync机制发现
created: 2026-07-31
updated: 2026-08-01
status: active
source: codex
tags: [qiezi, web, flask, cookie-vault, wake-bridge, port-guard, iptables, firewall]
decayType: derived
---

## 本次完成

### 1. Cookie Vault对接茄子采集器 (browser_controller.py)
- 鲁班写 CookieVaultClient 类: 从17530端口拉淘宝cookie注入Chrome
- _inject_vault_cookies(): 启动时自动注入, 有登录态打开首页, 无则打开登录页
- check_cookie_status(): 非阻塞状态检查, 返回vault_alive/count/has_m_h5_tk/needs_login/message
- refresh_from_vault(): 手动刷新按钮用
- is_logged_in(): 双重检查 _m_h5_tk + lgc/dnk/unb/cookie2
- gui_main.py 加Cookie状态栏(30秒轮询) + 过期弹窗 + "从Vault刷新Cookie"按钮

### 2. Web服务端 (web_server.py, 端口9213)
- Flask + 网页控制台, 替代PySide6桌面GUI
- API: /health /cookie-status /launch /collect /stop /logs /results /download /load-settings /save-settings /refresh-vault
- 采集任务后台线程跑, 日志推deque(maxlen=500), 前端轮询GET /logs
- stop机制: threading.Event, stop_check回调
- 网页控制台: 深色主题, 左侧参数+右侧日志+底部CSV列表

### 3. 唤醒桥9213注册
- wake_bridge.yaml 加 "茄子采集器Web(103)" 条目: 9213→103:9213
- schtasks任务 OnDemand_QieziWeb 注册(管理员PS脚本)
- start_web.bat 启动脚本

### 4. 101防火墙 — 关键教训
- PORT_GUARD链由 port-guard-sync.timer 每5分钟从 ports.json 重建
- 手动 iptables -I 加的规则会被定时任务清掉!
- 正确做法: 把端口注册到 /home/simon/SimonApp/port-registry/ports.json
- 然后手动触发 systemctl start port-guard-sync.service
- ports.json格式: {"port":9213, "service":"茄子采集器Web", "host":"linux", "pinned":true, ...}

### 5. Cookie Vault服务端绑定
- cookie_server.py 原绑定127.0.0.1, WSL无法访问
- 改为0.0.0.0后WSL和局域网都能访问

## 关键路径
| 文件 | 路径 |
|------|------|
| Web服务端 | I:\simonapp\qiezi_tab3_extract\web_server.py |
| 网页控制台 | I:\simonapp\qiezi_tab3_extract\templates\console.html |
| JS逻辑 | I:\simonapp\qiezi_tab3_extract\static\console.js |
| 启动脚本 | I:\simonapp\qiezi_tab3_extract\start_web.bat |
| 管理员配置脚本 | I:\simonapp\qiezi_tab3_extract\setup_admin.ps1 |
| browser_controller | I:\simonapp\qiezi_tab3_extract\lib\browser_controller.py |
| gui_main | I:\simonapp\qiezi_tab3_extract\gui_main.py |
| Cookie Vault服务端 | J:\SimonApp\AI-Workspace\active\20260730_cookie_auto_export\src\server\cookie_server.py |
| 唤醒桥配置 | 101:/home/simon/wake-bridge/wake_bridge.yaml |
| 端口注册表 | 101:/home/simon/SimonApp/port-registry/ports.json |

## 访问方式
- 浏览器: http://192.168.0.101:9213 (通过唤醒桥)
- 直连: http://192.168.0.103:9213

## 踩坑
1. port-guard-sync.timer 每5分钟清非注册端口 — 必须注册到ports.json
2. Windows防火墙需管理员权限加入站规则 — setup_admin.ps1
3. 鲁班claude -p长任务300秒timeout不够 — browser_controller.py读730行就超时
4. cookie_server.py绑定127.0.0.1 WSL连不上 — 改0.0.0.0
5. _m_h5_tk不是登录cookie, 是访问页面时动态生成的 — 注入登录态cookie后访问首页自动刷新
