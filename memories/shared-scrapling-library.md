---
name: shared-scrapling-library
description: Scrapling 爬虫框架——6个智能体共用的网页抓取工具，自适应解析+反爬绕过+Spider框架+MCP
created: 2026-06-30
updated: 2026-06-30
status: active
source: both
tags: [scraping, scrapling, tool, shared, crawler, mcp]
decayType: invariant
---

# Scrapling 爬虫框架（六智能体共享工具）

## 是什么
Python 自适应爬虫框架，单次请求到全站爬取都能搞定。解析器能学习网站变化自动重定位元素，fetcher 自带绕过 Cloudflare Turnstile，spider 框架支持并发/多会话/暂停恢复/代理轮换。

## 安装位置（103 Windows）
- venv: `D:\SimonApp\tools\scrapling-venv\`
- Python: `D:\SimonApp\tools\scrapling-venv\Scripts\python.exe`
- CLI: `D:\SimonApp\tools\scrapling-venv\Scripts\scrapling.exe`
- 浏览器依赖: 已 `scrapling install --force`（Chromium + 反指纹补丁版）

## 触发场景
- 触发: 需要抓网页/爬网站/批量提取数据时
- 触发: 普通爬虫被 Cloudflare/反爬拦截时
- 触发: 网站结构经常变，原脚本失效时（用 adaptive=True）
- 触发: 需要并发爬多个 URL/多会话路由时

## 行动（四种 fetcher 选择）
```python
# 1. 普通 HTTP（最快，简单网页）
from scrapling.fetchers import Fetcher
page = Fetcher.get('https://example.com')

# 2. 异步批量
from scrapling.fetchers import AsyncFetcher
page = await AsyncFetcher.fetch('https://example.com')

# 3. 动态渲染（JS 渲染的网页，用 Playwright）
from scrapling.fetchers import DynamicFetcher
page = DynamicFetcher.fetch('https://example.com', headless=True)

# 4. 隐身模式（绕 Cloudflare/反爬，最强）
from scrapling.fetchers import StealthyFetcher
StealthyFetcher.adaptive = True
page = StealthyFetcher.fetch('https://example.com', headless=True, network_idle=True)
```

## 行动（自适应解析，页面变了也能找回）
```python
# 第一次抓存元素特征
products = page.css('.product', auto_save=True)
# 网站改版后，用 adaptive=True 自动重定位
products = page.css('.product', adaptive=True)
```

## 行动（Spider 框架，并发爬取）
```python
from scrapling.spiders import Spider, Response

class MySpider(Spider):
    name = "demo"
    start_urls = ["https://example.com/"]
    async def parse(self, response: Response):
        for item in response.css('.product'):
            yield {"title": item.css('h2::text').get()}

MySpider().start()
```

## 行动（CLI 命令行直接抓，不用写代码）
```powershell
# 抓简单网页转 Markdown
D:\SimonApp\tools\scrapling-venv\Scripts\scrapling.exe extract get "https://blog.example.com" article.md

# 抓动态网页（浏览器渲染）
D:\SimonApp\tools\scrapling-venv\Scripts\scrapling.exe extract fetch "https://example.com" page.html

# 抓反爬网页（隐身模式）
D:\SimonApp\tools\scrapling-venv\Scripts\scrapling.exe extract stealthy-fetch "https://protected.com" data.html
```

## 行动（MCP 集成 AI 工作流）
scrapling 自带 MCP server，可注册到 Hermes mcp_servers.json：
```json
{
  "name": "scrapling",
  "transport": "stdio",
  "command": "D:\\SimonApp\\tools\\scrapling-venv\\Scripts\\python.exe",
  "args": ["-m", "scrapling.mcp"]
}
```

## OpenClaw Skill
官方包已就绪，OC 直接装：`openclaw skills install @d4vinci/scrapling-official`

## 避坑
- ❌ 直接 `pip install scrapling` 不装 fetchers → 无法导入 `scrapling.fetchers` → 必须用 `scrapling[all]` 或 `scrapling[fetchers]`
- ❌ 装 venv 模块缺失 → Windows 上 `python -m venv` 报 No module named venv → 用 `pip install virtualenv` + `python -m virtualenv`
- ❌ pypi.org 超时 → 国内必须换源 `-i https://pypi.tuna.tsinghua.edu.cn/simple`
- ❌ 浏览器没装直接跑 StealthyFetcher/DynamicFetcher → 报错 → 必须 `scrapling install --force` 一次性下载 Chromium + 补丁
- ❌ 命令行抓取被 prompt injection 攻击 → CLI 必须加 `--ai-targeted` 参数

## 升级路径
- 文档: https://scrapling.readthedocs.io/
- GitHub: https://github.com/D4Vinci/Scrapling
- 升级: `D:\SimonApp\tools\scrapling-venv\Scripts\python.exe -m pip install --upgrade scrapling[all] -i https://pypi.tuna.tsinghua.edu.cn/simple`

## 详情->
- 安装日志: `D:\SimonApp\tools\scrapling-install2.log`
- 浏览器下载日志: `D:\SimonApp\tools\scrapling-browsers.log`
- Obsidian 项目档案: `G:\Users\Administrator\Documents\BaiduSyncdisk\obsidian\10-AI互动库\02-项目档案\` 下 Scrapling 相关 md
