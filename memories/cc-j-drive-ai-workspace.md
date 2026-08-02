---
name: cc-j-drive-ai-workspace
description: J盘被指定为AI自治工作盘，所有AI工作产物集中在此
created: 2026-07-22
tags: [workspace, j-drive, codegraph, ai-autonomy, infrastructure]
decayType: decision
---

# J盘 = AI自治工作盘

## 核心决策（2026-07-22 主人指令）
- **J盘 (`/mnt/j/`) 是 AI 专属工作盘，人工不参与文件管理**
- 所有 AI 会话（Claude Code / Codex）启动后自动 cd 到 `/mnt/j/SimonApp/AI-Workspace/`
- 新任务自动在 `AI-Workspace/active/` 下创建文件夹（格式：YYYYMMDD_描述）
- 每个项目文件夹必须有 README.md 做文件索引
- 任务完成后移到 `AI-Workspace/archive/`
- 全局索引在 `AI-Workspace/INDEX.md`

## 已完成配置
1. ✅ launch-claude-agents.sh → 加了 `cd /mnt/j/SimonApp/AI-Workspace`
2. ✅ launch-codex-agents.sh → 加了 `cd /mnt/j/SimonApp/AI-Workspace`
3. ✅ WSL Codex (CC Switch).bat → 改了 cd 路径
4. ✅ Codex config.toml → 加了 `/mnt/j` 和 `/mnt/j/SimonApp/AI-Workspace` trusted
5. ✅ Claude settings.json → filesystem MCP 加了 `/mnt/j`
6. ✅ J盘根目录 AGENTS.md → AI 工作规则
7. ✅ AI-Workspace/AGENTS.md → 详细工作区规则
8. ✅ AI-Workspace/scripts/new-task.sh → 自动建任务文件夹+索引
9. ✅ AI-Workspace/scripts/sync-codegraph.sh → CodeGraph 批量索引同步
10. ✅ AI-Workspace/.codegraph → CodeGraph 已初始化
11. ✅ Hermes 记忆（本文件）

## 禁止事项
- ❌ 禁止在桌面创建任何文件
- ❌ 禁止在 /home/simon 或 /tmp 创建持久化文件
- ✅ 所有文件只在 /mnt/j/ 下创建

## 与记忆系统联动
- Hermes 记忆库: `/home/simon/.hermes/memories/` — 跨会话持久记忆
- CodeGraph MCP: 已配置，可用 codegraph_context/search/trace/explore
- AI-Workspace INDEX.md: 所有任务的一行索引
