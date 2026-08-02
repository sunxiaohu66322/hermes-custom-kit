---
name: cd-qiezi-web-vault-integration-20260731
description: 茄子采集器从桌面GUI改Web服务+Cookie Vault对接+唤醒桥9213注册+Cookie过期提醒
created: 2026-07-31
updated: 2026-07-31
status: active
source: codex
tags: [qiezi, web, flask, cookie-vault, wake-bridge, 9213, cookie-expiry]
decayType: derived
---

## 完成事项

### 1. Cookie Vault对接 (browser_controller.py)
- 新增CookieVaultClient类: 从17530端口拉淘宝cookie
- _inject_vault_cookies(): Chrome启动时自动注入cookie
- is_logged_in(): 双重检查(_m_h5_tk + 登录态cookie)
- check_cookie_status(): 非阻塞状态dict给GUI/Web用
- refresh_from_vault(): 手动刷新按钮用
- 鲁班完成核心代码, 墨工完成GUI状态栏+过期提醒

### 2. Web服务端 (web_server.py)
- Flask 3.1.0, 端口9213, 绑定0.0.0.0
- 12个API路由: /health /cookie-status /launch /collect /stop /logs /refresh-vault /results /download /load-settings /save-settings /collect-status
- 采集任务在后台线程跑, 日志写deque(maxlen=500), 前端轮询
- 网页控制台: 深色主题, Cookie状态栏, 关键词输入, 实时日志, CSV下载

### 3. 唤醒桥对接 (9213)
- wake_bridge.yaml注册: 101:9213 → 103:9213
- health_path: /health, startup_timeout: 20
- 101防火墙PORT_GUARD链放行9213 tcp/udp
- iptables规则已持久化(iptables-save)
- schtasks任务OnDemand_QieziWeb脚本已写(需管理员注册)

### 4. Cookie过期提醒机制
- 状态栏每30秒检查(GUI) / 每次请求检查(Web)
- 过期: 红色+弹窗"淘宝Cookie已过期,请重新登录"
- >24小时: 黄色提醒
- 正常: 绿色显示cookie条数

## 关键路径
- Web服务端: I:\simonapp\qiezi_tab3_extract\web_server.py
- 网页控制台: I:\simonapp\qiezi_tab3_extract\templates\console.html
- JS逻辑: I:\simonapp\qiezi_tab3_extract\static\console.js
- 启动脚本: I:\simonapp\qiezi_tab3_extract\start_web.bat
- schtasks注册: /mnt/j/SimonApp/AI-Workspace/active/20260731_qiezi_web_vault/src/register_schtasks.ps1

## 访问方式
- 本机: http://192.168.0.103:9213
- 远程(通过唤醒桥): http://192.168.0.101:9213
- Cookie Vault: http://192.168.0.101:9212

## 避坑
1. 101防火墙PORT_GUARD链: 新端口必须INSERT到REJECT规则之前,不能append
2. iptables-save后规则顺序可能变,需检查
3. 鲁班claude -p长任务容易超时(300秒),短任务OK
4. Cookie服务端默认绑定127.0.0.1,WSL访问需改0.0.0.0
5. _m_h5_tk不是登录cookie,是访问淘宝页面时动态生成的
