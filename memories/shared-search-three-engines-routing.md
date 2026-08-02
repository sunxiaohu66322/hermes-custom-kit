---
name: shared-search-three-engines-routing
description: 三套网络搜索引擎(Tavily/AnySearch/DuckDuckGo)的分工路由规则，所有 Code Agent 共读
created: 2026-07-18
updated: 2026-07-18
status: active
source: claude_code
tags: [search, routing, tavily, anysearch, duckduckgo, multi-agent]
decayType: invariant
---

# 三套搜索引擎配合路由规则

六智能体(Hermes/CC/Codex/OC/ZCode/TRaE)共享同一套网络搜索能力。三套引擎**不重复搜同一个 query**，按 query 类型路由，覆盖互补。

## 三套引擎定位

| 引擎 | 角色 | 强项 | 弱项 | 接入 |
|| **wigolo** | 🆕 本地全能+免费无限 | 18引擎并行+rank fusion+ML rerank,本地缓存秒回,research/agent综合 | 首次需下载模型~1.5GB,无垂直领域 | MCP (stdio) ||
|------|------|------|------|------|
| **Tavily** | 🥇 通用主力 | AI 优化摘要+相关性打分，质量最高，有整页提取 | dev key 配额小(共享更快耗尽)，无垂直领域 | MCP server (远程 URL) |
| **AnySearch** | 🥈 垂直+批量+兜底 | 独家结构化垂直搜索(金融/学术/法律/code/IP/健康等)，batch_search 并行，整页 Markdown 提取，匿名可用 | 第三方新服务，通用搜索未必超 Tavily | CLI skill (Python) |
| **DuckDuckGo** | 🥉 免费兜底 | 完全免费无限，无需 key | 无摘要、无垂直、无整页、中文弱 | MCP server (本地 stdio) |

## 路由规则（按 query 类型自动选）

1. **精确事实/通用查询**（如"Rust tokio 怎么用"）→ **Tavily 一个就够**，不并行三套。
2. **垂直领域查询**（金融/学术/法律/IP/CVE/DOI/专利/医疗/code 等）→ **AnySearch**，先 `get_sub_domains --domain <域>` 再 `search --sub_domain`。Tavily/DuckDuckGo 做不了结构化垂直。
3. **多意图/批量查询**（一次要查多个独立问题）→ **AnySearch `batch_search`** 并行，比串行 Tavily 快。
4. **Tavily 配额耗尽/key 失效** → fallback **AnySearch**(key 版高配额)。
5. **AnySearch 也挂了** → 最后 fallback **DuckDuckGo**(永不耗尽)。
6. **需要整页正文** → AnySearch `extract <url>`(输出 Markdown) 或 Tavily extract。

## 不要做的事

- ❌ **无脑三套并行搜同一 query** —— 结果三份重叠，AI 读三遍反而更慢、烧 token。只在 query 模糊/多意图时才并行(用 AnySearch batch_search)。
- ❌ **每次都跑 `doc` 命令** —— runtime.conf 已配好，直接用 `search`/`batch_search`/`extract`。

## 各 Agent 当前接入状态 (2026-07-30 WSL迁移后更新)

| Agent | Tavily | AnySearch | DuckDuckGo | Firecrawl | GitHub MCP | 备注 |
|-------|--------|-----------|------------|-----------|------------|------|
| WSL Hermes | ✅ MCP(http) | ✅ CLI skill | ✅ MCP(stdio) | ✅ MCP(stdio) | ✅ MCP | web.search_backend=tavily, ddgs已装 |
| WSL Claude Code | ✅ MCP(stdio) | ✅ skill | ✅ MCP(stdio) | ✅ MCP(stdio) | ✅ MCP | .claude.json已更新 |
| WSL Codex | ✅ MCP | ✅ skill | ✅ MCP | ✅ MCP | ✅ MCP | config.toml已更新 |
| Windows CC | ✅ MCP | ✅ skill | ✅ MCP | ✅ MCP | ✅ MCP | 原始配置完好 |
| Windows Codex | - | - | - | - | - | 未检查(已迁WSL) |

## 关键路径速查

- **Win CC MCP 配置在 `~/.claude/mcp.json`（不是 .claude.json！）** —— 含 tavily/duckduckgo/firecrawl 等 18 个 server。查 Win CC MCP 先看这个文件。
- WSL CC MCP 配置在 `~/.claude.json` 的 mcpServers 字段（标准位置）。
- AnySearch CLI: `python3 <skill_dir>/scripts/anysearch_cli.py`
- Tavily key: `tvly-dev-cabU...QneO` (dev key, 配额共享)
- AnySearch key: `as_sk_86d11eb7...` (写各 skill 的 .env)
- AnySearch 注册接口: `POST https://api.anysearch.com/v1/auth/email/register` (一个邮箱,无验证码)

## 相关记忆
- [[cc-hermes-webui-crash-loop-fix]] — 连不上的 MCP 拖慢启动,装 MCP 前确认能跑
- [[cx-codex-junction-config-topology]] — Codex 三盘 junction,改 F=改 I 真实文件
- [[shared-five-agents-iron-rule]] — 六智能体共享规则
