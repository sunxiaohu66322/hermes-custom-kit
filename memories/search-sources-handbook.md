---
name: search-sources-handbook
description: 搜索渠道速查手册——11渠道分类+5套MCP搜索引擎+路由表
created: 2026-07-31
updated: 2026-07-31
status: active
tags: [search, handbook, reference, mcp]
decayType: invariant
---

# 搜索渠道速查手册

## 5套已对接MCP搜索引擎

| 引擎 | MCP 工具名 | 角色 | 优势 |
|------|-----------|------|------|
| **Tavily** | `mcp__tavily__tavily_search` | 主力 | AI优化摘要，质量最高 |
| **wigolo** | `mcp__wigolo__search` | 本地全能 | 18引擎并行，免费无限，有缓存 |
| **DuckDuckGo** | `mcp__duckduckgo__search` | 兜底 | 完全免费 |
| **Firecrawl** | `mcp__firecrawl__firecrawl_search` | 抓取+提取 | 26个工具，结构化提取 |
| **GitHub** | `mcp__github__search_repositories` / `mcp__github__search_code` | 代码搜索 | 仓库+代码搜索 |

## 11渠道分类

| 编号 | 渠道 | API/命令 |
|------|------|---------|
| ① | VS Code Marketplace | https://marketplace.visualstudio.com/ |
| ② | GitHub | `mcp__github__search_repositories` / API: `curl "https://api.github.com/search/repositories?q=关键词"` |
| ③ | npm/pypi | `npm search 关键词` / https://pypi.org/search/?q=关键词 |
| ④ | 中文社区 | 掘金 juejin.cn / CSDN / 知乎 |
| ⑤ | Everything(本机) | `curl "http://127.0.0.1:54322/search?query=关键词&max=20"` |
| ⑥ | CodeGraph(项目内) | `codegraph search <符号>` / `codegraph context <任务>` |
| ⑦ | 记忆库 | `search_files pattern=关键词 path=/mnt/i/.hermes/memories` |
| ⑧ | Hugging Face | `curl "https://huggingface.co/api/models?search=关键词&limit=5"` |
| ⑨ | ModelScope/AI Studio | modelscope.cn / aistudio.baidu.com |
| ⑩ | Gitee/极狐/GitCode | `curl "https://gitee.com/api/v5/search/repositories?q=关键词"` |
| ⑪ | 其他包管理器 | crates.io / pkg.go.dev / mvnrepository.com / hub.docker.com |

## 路由表 — 按任务类型选渠道

| 任务类型 | 主渠道 | 次选渠道 |
|---------|--------|---------|
| AI模型/数据集 | ⑧HuggingFace + ⑨ModelScope | ②GitHub |
| 找库/代码/开源项目 | ②GitHub + ③npm/pypi | ⑩Gitee |
| 找插件/IDE扩展 | ①VS Code Marketplace | ④掘金/CSDN |
| 国内开源项目 | ⑩Gitee + ⑩GitCode | ②GitHub |
| Rust生态 | ⑪crates.io + ②GitHub | — |
| Go生态 | ⑪pkg.go.dev + ②GitHub | — |
| 容器/部署 | ⑪Docker Hub + ②GitHub | — |
| 中文教程/踩坑 | ④掘金/CSDN | ②GitHub + ⑩Gitee |
| 深度研究/调研 | wigolo(research) + Tavily(research) | ②GitHub + ④中文 |

## 搜索规则
1. 至少搜2个渠道交叉验证
2. 优先用 MCP 工具（已对接5套搜索引擎）
3. 找到方案先汇报，不直接动手写代码
4. star>100 的项目可直接用/封装
