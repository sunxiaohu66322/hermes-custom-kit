---
name: shared-codegraph-setup
description: CodeGraph 代码知识图谱安装配置和已索引项目清单
created: 2026-06-19
updated: 2026-06-19
status: active
source: codex
tags: [codegraph, mcp, code-intelligence, infrastructure]
decayType: invariant
---

## CodeGraph 概述

AI编程助手的代码知识图谱引擎。用tree-sitter解析代码，存入SQLite，通过MCP供Codex/Claude Code/Hermes查询。
官方仓库: https://github.com/colbymchenry/codegraph

## 安装位置

| 主机 | 路径 | 版本 | 安装方式 |
|------|------|------|----------|
| 103 (Windows) | `I:\codegraph\current\` | v1.0.1 | GitHub Release 自包含包 |
| 101 (Linux) | `/usr/local/bin/codegraph` | v0.9.9 | npm 全局安装 |

## Agent MCP 接入

| Agent | 103 | 101 |
|-------|-----|-----|
| Codex CLI | ✅ `~\.codex\config.toml` | — |
| Claude Code | ✅ `~\.claude\settings.json` | ✅ `~/.claude/settings.json` |
| Hermes | ✅ `I:\.hermes\config.yaml` | ✅ `~/.hermes/config.yaml` |

MCP命令: `codegraph serve --mcp`
103的config.toml中command已配置为完整路径 `I:\codegraph\current\bin\codegraph.cmd`

## 已索引项目

### 103 本地 (Windows)

| 项目 | 路径 | 节点数 | 边数 | DB大小 |
|------|------|--------|------|--------|
| Hermes Agent 主项目 | `D:\Hermes-Agent` | 53,055 | 51,105 | 122 MB |
| Hermes 控制面板 | `C:\Users\Administrator\hermes-agents-panel` | 9,324 | 20,164 | 21 MB |
| Hermes 配置 (Win) | `I:\.hermes-config` | 15,173 | 33,210 | 38 MB |
| SimonApp 工作区 | `D:\SimonApp` | 55,133 | 55,521 | 221 MB |
| Scrapling | `Y:\projects\Scrapling` | 2,226 | 5,475 | 4.5 MB |

### 101 远程 (Linux)

| 项目 | 路径 | DB大小 |
|------|------|--------|
| Hermes Agent (精简版) | `/home/simon/hermes-agent` | 428 KB |
| Hermes 配置 (Linux) | `/home/simon/hermes-config` | 36 MB |
| OpenClaw | `/home/simon/openclaw` | 71 MB |
| CC-Switch | `/home/simon/cc-switch` | 47 MB |

## 常用命令

```bash
# 新项目建索引
cd 项目目录 && codegraph init -i

# 更新索引
codegraph sync

# 查看状态
codegraph status

# 完全重建
codegraph index -f
```

## 资产管理登记

AssetManager ID: A0355, 分类: 工具

## 注意事项

- CodeGraph索引存放在项目目录的 `.codegraph/` 下，应加入 `.gitignore`
- 103的 `D:\SimonApp` 索引较大(221MB)，可能需要排除某些子目录
- 101的 openclaw/cc-switch 索引在后台完成
- 遥测已关闭: `codegraph telemetry off`
- 旧版npm shim已清理，`E:\NodePackages\codegraph.cmd` 是重定向wrapper