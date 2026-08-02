---
name: shared-wsl-search-migration
description: WSL迁移后恢复搜索能力——MCP servers对接+web搜索后端+API keys+开源平台扩展
created: 2026-07-30
updated: 2026-07-30
status: active
source: hermes
tags: [wsl, migration, search, mcp, tavily, duckduckgo, firecrawl, github, anysearch]
decayType: invariant
---

## [WSL搜索迁移] WSL迁移后恢复搜索能力——MCP对接+web搜索后端+API keys+开源平台扩展

Windows→WSL迁移后所有搜索配置丢失。已恢复4套搜索引擎+GitHub MCP+AnySearch CLI。

### 已对接的搜索渠道

| 引擎 | 接入方式 | 状态 | 备注 |
|------|---------|------|------|
| Tavily | Hermes MCP(http) + CC MCP(stdio) | ✅ | key完整,远程MCP |
| DuckDuckGo | Hermes MCP(stdio) + CC MCP(stdio) | ✅ | 免费,无key |
| Firecrawl | Hermes MCP(stdio) + CC MCP(stdio) | ✅ | key被redacted,免费模式可用 |
| AnySearch | CLI skill | ✅ | key完整 |
| DDGS(built-in) | pip install ddgs 到hermes .venv | ✅ | 免费兜底 |
| GitHub | Hermes MCP + CC MCP | ✅ | token被redacted |
| web_search_backend | config.yaml web.search_backend=tavily | ✅ | 内置web_search工具 |

### 关键修复

1. **mcp包版本**: mcp 2.0重命名了streamablehttp_client→streamable_http_client,导致Hermes检测_MCP_HTTP_AVAILABLE=False。降级到mcp 1.28.1(两个API名都支持)
2. **Hermes venv**: .venv(不是venv)在/home/simon/hermes-agent/.venv/,需用.venv/bin/pip装包
3. **Firecrawl/GitHub key**: Windows端mcp.json中key被redacted(含...),需主人提供真实key
4. **AnySearch**: WSL端skill完整(/home/simon/.claude/skills/anysearch/),.env有key

### 配置文件位置

- Hermes MCP: /mnt/i/.hermes/config.yaml → mcp_servers section
- Hermes .env: /mnt/i/.hermes/.env (TAVILY/FIRECRAWL/ANYSEARCH/GITHUB_TOKEN)
- CC MCP: /home/simon/.claude.json → mcpServers
- Codex MCP: /home/simon/.codex/config.toml → [mcp_servers.*]
- AnySearch: /home/simon/.claude/skills/anysearch/.env

### 避坑

- mcp 2.0不兼容Hermes的streamable_http检测,必须用1.28.1
- hermes mcp add需要交互式输入,用printf 'Y\n'管道
- .env中key被Hermes自动redact(...),不是真实值
- 详情→ memos:搜索迁移

### wigolo 评估结论 (2026-07-30)

**值得引入，已安装。**

wigolo 是本地优先的 AI 搜索 MCP，3.8k star，AGPL-3.0 开源。
- 10个工具: search/fetch/crawl/extract/cache/find_similar/research/agent/diff/watch
- 18个搜索引擎并行+rank fusion+ML rerank，完全免费无key
- 本地缓存+向量索引，重复查询秒回
- 可选 Gemini key 启用 research/agent 综合功能
- 已配 GEMINI_API_KEY 启用综合功能

**与现有搜索引擎的定位:**
| 引擎 | 角色 | 优势 |
|------|------|------|
| Tavily | AI优化摘要搜索 | 质量最高 |
| wigolo | 本地免费全能搜索 | 18引擎并行,免费无限,有缓存 |
| DuckDuckGo | 免费兜底 | 无限免费 |
| Firecrawl | 网页抓取+结构化提取 | 26个工具 |
| AnySearch | 垂直领域搜索 | 结构化垂直(金融/学术/法律) |
| DDGS | 内置兜底 | Hermes web_search内置 |

**总搜索工具数: 5(MCP) + 10(wigolo) + 26(firecrawl) + 26(github) + 5(tavily) + 2(ddg) = 74个搜索相关工具**
