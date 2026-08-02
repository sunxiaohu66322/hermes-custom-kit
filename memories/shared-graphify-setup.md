---
name: shared-graphify-setup
description: graphify知识图谱skill跨agent安装配置;与CodeGraph互补边界
created: 2026-07-18
updated: 2026-07-18
status: active
source: claude-code
tags: [graphify, knowledge-graph, code-intelligence, skill, cross-agent]
decayType: invariant
---

## graphify 是什么

跨平台 AI coding skill(Claude Code/Codex/Cursor/Gemini/Copilot/Hermes等20+)。把代码/文档/PDF/图片/视频变成**可查询知识图谱**(graph.html可视化 + GRAPH_REPORT.md + graph.json)。代码用 tree-sitter 本地AST解析(**不走LLM、不离开本机**),非代码资产走模型语义层。

GitHub: https://github.com/Graphify-Labs/graphify | PyPI包名 `graphifyy`(双y) | v0.9.19

## 安装架构(2026-07-18)

graphify 命令本体在 **Windows 侧** `F:\Users\Administrator\.local\bin\graphify.exe`(Win 的 uv 装的,因 WSL 无 uv/pip/网络出口)。

WSL 调用靠 `~/.local/bin/graphify` 包装脚本(exec Windows .exe 透传 $@)。`~/.local/bin` 已加进 ~/.bashrc PATH。

**路径必须传 Windows 风格**(`D:\SimonApp\X`),传 WSL `/mnt/d/...` graphify.exe 不认。

skill 注册(用户级全局,两端都装):
- Codex(墨工): `F:\Users\Administrator\.codex\skills\graphify\` → WSL `~/.codex/skills/graphify` 天然同路径可见
- Claude Code(鲁班): `F:\Users\Administrator\.claude\skills\graphify\` → WSL `~/.claude/skills/graphify` 手动软链(WL ~/.claude 非F盘软链)
- Codex config.toml `[features] multi_agent = true` 已存在(graphify要求)

## 用法

- `/graphify <win路径>` 全流程 / `--code-only` 只代码(免API) / `--update` 增量 / `--no-viz` 跳可视化
- `graphify query "问题"` BFS查 / `graphify path A B` 最短路径 / `graphify explain X` 节点解释 / `graphify affected X` 反向影响
- `graphify extract <win路径> --code-only` headless纯代码(验证/CI用)
- 默认全流程缺openai包会因文档语义层失败而中断、不产graph.json → **先 `extract --code-only` 跑通代码**
- 非代码(文档/PDF/图片/视频)需配模型: `--backend openai --model X` + `OPENAI_BASE_URL`/`OPENAI_MODEL`(可接讯飞兼容端点) 或 `--backend ollama`

## 与 CodeGraph 互补边界(重要,别让两套打架)

| 场景 | 用哪个 |
|------|--------|
| 已索引 .codegraph/ 的项目(代码查询) | **CodeGraph**(CLAUDE.md铁律),鲁班优先 codegraph_* MCP |
| 非代码资产(PDF/图片/视频/文档)进图谱 | **graphify**(CodeGraph不支持) |
| Codex/墨工查代码(墨工没CodeGraph MCP) | **graphify** |
| 中文docstring/`# NOTE:`注释抽成节点 | **graphify**(CodeGraph不做) |

别在已 .codegraph 项目里跑 graphify 全量,重复建图浪费。两套并存是按"资产类型+agent"分工,不是重叠。

## 验证记录

2026-07-18 在 D:\SimonApp\Launcher(16 py文件)跑 `extract --code-only`:140节点/216边/7社区。query/explain 跑通,中文docstring正确抽成 first-class rationale 节点。验证后清理测试产物。

## 待办(可选)

- 给 Hermes 主控装: `graphify hermes install`(写到 ~/.hermes/skills/graphify/)
- 给文档/视频场景配 OPENAI_BASE_URL 接讯飞端点跑语义层
- 评估是否给 Codex 装 PreToolUse hook(--project才装,用户级没装;hook硬编码Win路径在WSL会坏,暂不装)

相关: [[shared-codegraph-setup]] [[cx-codegraph-ops]] [[shared-search-three-engines-routing]]
