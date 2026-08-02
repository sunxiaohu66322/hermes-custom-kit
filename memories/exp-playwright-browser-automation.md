---
decayType: lesson
---
# Playwright MCP 浏览器自动化方案

> 103机器 2026-07-20 墨工交付

## 替代紫鸟

紫鸟破解失败(7层防御),改用 Playwright+Chrome CDP。验证通过。

## 核心组件

- Chrome 常驻: cmd /c start 启动(绑定桌面会话), --remote-debugging-port=9301-9312
- Playwright: connect_over_cdp 连接,不嵌入
- Profile: 复用主人现有 J:\from-I-drive\browser_profiles\chrome_user_data, Profile 1-12 带登录态
- MCP Server: D:\SimonApp\tools\playwright-mcp\mcp-server.js (9工具,CC写)
- 配置: D:\SimonApp\tools\profile-manager\profiles.yaml (12店)

## 关键坑

1. Chrome 启动必须 cmd /c start, Popen直接启动会几秒退出(无GUI会话)
2. 同 user-data-dir 不能同时多实例(SingletonLock), 按需启动单个
3. MCP 必须用 Windows node(C:\Program Files\nodejs\node.exe), WSL 127.0.0.1 连不到 Chrome
4. 抖店是 SPA, URL 变了内容不变, 要 click_text 点菜单

## MCP工具清单

list_profiles/open_profile/close_profile/navigate/click/fill/screenshot/eval/batch_run
缺失(补全中): wait_for/scrape/click_text/download/wait_for_download

## 使用

从 pm import find_profile,launch; launch(find_profile('01'))
playwright connect_over_cdp('http://127.0.0.1:9301')

## 光盾总控

8765 = codex_lite.web.app (PID 28560). 导出数据最终推送至此.

## 状态

原型验证通过. CC 补全MCP工具中. 商品导出待录制器修好后做.
