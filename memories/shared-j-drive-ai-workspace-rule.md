---
name: J盘AI工作盘规则
description: 所有AI工作产物统一存放在J盘AI-Workspace，禁止往桌面写临时文件
created: 2026-07-22
tags: [workspace, j-drive, codegraph, project-index, iron-rule]
decayType: invariant
---

# J 盘 AI 自治工作盘（2026-07-22 建立）

## 核心规则

J 盘（/mnt/j/）是 AI 专属工作盘。所有 AI 会话（Claude Code / Codex）的文件产物只在 J 盘创建。

## 工作区位置

- 根目录：`/mnt/j/SimonApp/AI-Workspace/`
- 活跃任务：`/mnt/j/SimonApp/AI-Workspace/active/YYYYMMDD_描述/`
- 归档任务：`/mnt/j/SimonApp/AI-Workspace/archive/YYYYMMDD_描述/`
- 主索引：`/mnt/j/SimonApp/AI-Workspace/INDEX.md`
- 规则文件：`/mnt/j/AGENTS.md` 和 `/mnt/j/SimonApp/AI-Workspace/AGENTS.md`

## 新任务流程

1. 读 INDEX.md 查找相关历史任务
2. 在 active/ 下建文件夹 `YYYYMMDD_简短描述`
3. 在文件夹内建 README.md（项目说明+文件索引）
4. 所有产物在该文件夹内
5. 任务完成后移到 archive/，更新 INDEX.md

## 禁止事项

- 禁止在桌面（/mnt/g/Users/Administrator/Desktop/ 或 /mnt/f/Users/Administrator/Desktop/）创建任何文件
- 禁止在 /home/simon/ 或 /tmp/ 创建需要持久化的文件
- 所有文件只在 /mnt/j/ 下创建

## 已集成系统

- **CodeGraph**：MCP 已配置，AI-Workspace 已初始化索引。有代码的项目用 `codegraph init -i <path>` 建索引
- **Hermes 记忆库**：`/home/simon/.hermes/memories/` — 跨会话持久记忆
- **Obsidian 知识库**：`G:\Users\Administrator\Documents\BaiduSyncdisk\obsidian\10-AI互动库\`

## 启动脚本已修改

- `/home/simon/launch-claude-agents.sh` → cd /mnt/j/SimonApp/AI-Workspace
- `/home/simon/launch-codex-agents.sh` → cd /mnt/j/SimonApp/AI-Workspace
- `WSL Codex (CC Switch).bat` → cd /mnt/j/SimonApp/AI-Workspace
