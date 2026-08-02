---
decayType: lesson
---
# 经验胶囊：Cookie Vault — MV3 扩展改造 + 本地服务端架构

## 问题描述
需要从浏览器中集中管理所有网站的 Cookie，供其他程序通过 HTTP API 读取使用。

## 场景
- 电商多账号管理（12个抖店矩阵号）
- 不同 Profile 登录不同账号
- Cookie 需要持久化存储，支持按域名+账号区分
- 其他程序/AI 需要直接读取 Cookie，不能每次都登录

## 解决方案

### 架构：扩展 + 本地服务端 + SQLite
```
Tabbit 浏览器 (Cookie-Editor 改造版 v1.13.3)
  └─ chrome.cookies.getAll({}) 全量读取
       └─ POST http://127.0.0.1:17530/upload
            └─ Python HTTP Server (cookie_server.py)
                 └─ SQLite (cookie_vault.db)
```

### 关键技术决策

1. **手动触发优于自动监控** — 主人明确要求点击按钮才扫描，不用 alarms 持续监控
2. **服务端中转优于 externally_connectable** — 网页控制台通过服务端队列触发插件扫描，不依赖 externally_connectable（Tabbit 浏览器支持不稳定）
3. **插件 alarms 轮询待刷新队列** — 每 15 秒检查服务端 /pending-scans，有任务就执行，执行完休眠
4. **父域登录检测** — www.bilibili.com 的 Cookie 没有 SESSDATA，但父域 bilibili.com 有，需要跨域判断
5. **JS 外部文件** — 前端 JS 从 HTML 分离到 console_app.js，避免 sed 增量修改导致函数嵌套

### 避坑指南

1. **MV3 Service Worker "无效"** — 删掉 onConnect 监听器会导致 devtools 页面 runtime.connect 失败，SW 被标记无效。必须保留完整的原版消息处理逻辑
2. **externally_connectable 不可靠** — Chromium 内核浏览器对 externally_connectable 支持不一致，改用服务端中转 + alarms 轮询更可靠
3. **console.html 增量修改陷阱** — 用 sed 多次修改 HTML 内联 JS 会导致函数嵌套、括号不闭合。解决方案：JS 全部移到外部 console_app.js
4. **manifest 字段报错** — optional_host_permissions、minimum_chrome_version、offline_enabled、side_panel 等字段在 Tabbit 浏览器会报错，需要全部移除
5. **URL.createObjectURL 在 SW 中不可用** — Service Worker 环境没有 URL.createObjectURL，文件下载需要改用 data: URL 或直接 fetch POST

## 工具
- chrome.cookies API (MV3)
- chrome.alarms API (轮询)
- Python http.server + sqlite3
- CodeGraph (代码索引)

## 成功标准
- 插件 Service Worker 正常加载，无"无效"状态
- 网页控制台一键扫描/单域名刷新正常工作
- HTTP API 返回三种格式的 Cookie (json/header/netscape)
- 登录状态检测准确（含父域继承）

## 失败处理
- 插件 SW 无效 → 恢复完整原版 onConnect + handleMessage 逻辑
- 网页按钮不响应 → 检查 JS 是否在全局作用域（不要嵌套在 try 块内）
- 登录状态误判 → detect_login_with_parent 检查父域 Cookie

## 相关文件
- 归档：archive/20260730_cookie_auto_export/
- README：对外 API 对接文档
- CodeGraph 索引已建立

## 标签
#MV3 #Cookie #SQLite #浏览器扩展 #HTTP API
