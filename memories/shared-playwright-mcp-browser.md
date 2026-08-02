---
name: playwright-mcp-browser-control
type: experience
created: 2026-07-20
tags: [playwright, mcp, browser, automation, douyin]
decayType: invariant
---

# Playwright MCP 浏览器控制方案

## 用途
AI 通过 MCP 协议控制 Chrome 浏览器,替代紫鸟。支持 12 个抖店 profile 独立登录态。

## 核心组件
- profile-manager: D:\SimonApp\tools\profile-manager\ (pm.py + profiles.yaml)
- mcp-server: D:\SimonApp\tools\playwright-mcp\mcp-server.js (9+工具)
- Chrome 数据: J:\from-I-drive\browser_profiles\chrome_user_data (Profile 1-12 带登录态)

## 启动方式
1. 启动单个 Chrome: `python D:\SimonApp\tools\profile-manager\pm.py` 调 launch(find_profile("01"))
   - 必须用 cmd /c start 启动(绑定桌面会话,否则几秒退出)
2. MCP server: `C:\Program Files\nodejs\node.exe D:\SimonApp\tools\playwright-mcp\mcp-server.js`
   - 必须 Windows node(WSL 127.0.0.1 连不到 Chrome)
3. Playwright 连接: connect_over_cdp("http://127.0.0.1:9301")

## 关键坑
- Chrome 同 user-data-dir 不能多实例(SingletonLock) → 按需启动单个
- WSL python 连不到 Windows 127.0.0.1 → 用 Windows python 或 192.168.0.103
- SPA 页面用 domcontentloaded + wait_for_selector,不用 networkidle
- 抖店 URL 改了不自动切页面,要 click_text 点菜单

## MCP 工具
list_profiles/open_profile/close_profile/navigate/click/fill/screenshot/eval/batch_run
(补全中: wait_for/scrape/click_text/download/wait_for_download)

## 配置
mcpServers 配置示例:
{"command":"C:\\Program Files\\nodejs\\node.exe","args":["D:\\SimonApp\\tools\\playwright-mcp\\mcp-server.js"]}
