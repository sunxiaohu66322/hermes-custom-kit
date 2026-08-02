---
name: skill-hub-direct-trigger-scripts
description: Skill Hub直接触发脚本汇总——给执行类skill写直接触发脚本/映射表,智能体看到触发词直接调,不重新编排
metadata:
  type: project
decayType: derived
---

主人抱怨: 很多skill本来逻辑完善,但智能体每次触发都要重新编排(想步骤/找脚本/拼命令),太慢太麻烦。2026-07-18给执行类skill写直接触发脚本+映射表,让触发更快。

## 已写的直接触发脚本(5个)

| skill | 脚本路径 | 作用 |
|---|---|---|
| see-screenshot | `F:\vision-models\see_shot.py` | 取Ditto最新图→调see_screenshot→输出。`python see_shot.py [hint]` |
| file-organizer | `00-canonical/file-organizer/scripts/file_organizer.py` | 整理目录:dry-run预览→execute移动→undo回滚。`--mode type/date` |
| json-canvas | `00-canonical/json-canvas/scripts/canvas_tool.py` | create/add-node/add-edge/validate,自动生成16位hex ID+校验引用 |
| browserclaw-bridge | `00-canonical/browserclaw-bridge/scripts/bc_ops.py` | 5合1:status/navigate/click_text/fill/snapshot。`bc_ops.py status <cdp_port>` |
| engine | `00-canonical/engine/scripts/engine_page_check.py` | 启动dev server+Playwright截图+console错误+报告.md |

## 加了触发词→命令映射表的(2个,CLI已直接,缺映射)
- **defuddle**: SKILL.md顶部加速查表("读这个网页"→`defuddle parse <url> --md`)
- **obsidian-cli**: SKILL.md顶部加速查表("读笔记X"→`obsidian read file="X"`,10个高频意图)

## 分发状态
- 5个脚本 + 6个改动SKILL.md 已同步到8个Windows Agent(10-claude-code/20-codex/hermes/trae/openclaw/zcode/opencode/codex-C),WSL Claude经软链自动有。
- 共48个SKILL.md + 32个脚本文件同步。Hermes=UTF-8 BOM,其余=UTF-8。

## 审查结论(哪些该/不该脚本化)
- **A类已可直接触发(5)**: codex-instruct/everything-search/ditto-screenshot/抖音流水线/视觉三件套 — 本来就有脚本/MCP。
- **B类本次新写(5高)**: 上面5个直接触发脚本。
- **C类不该脚本化(18)**: superpowers体系方法论(brainstorming/debugging/TDD/code-review/executing-plans/writing-plans等) — 本质是教智能体怎么想,强行脚本化反而坏事,保持"智能体读SKILL.md自己编排"是对的。

## 注意
- browserclaw脚本(bc_ops.py)跑在**1号Linux**(常驻Chrome+CDP),非103 Windows。WSL测不了实际运行,只验证了语法+import。
- engine_page_check.py 需 `pip install playwright && playwright install chromium`,未装时脚本会提示。
- see_shot.py 用Windows venv python跑(`F:\vision-models\venv\Scripts\python.exe`)。
- KEEP_ALIVE=2m(2026-07-18主人定,不常驻,性能吃不消)。模型冷启动27s可接受,热调用0.4s。

## 触发方式核心
智能体看到执行类skill触发词:**直接调脚本/MCP工具**,不要重新编排流程。MCP工具(如see_screenshot)在会话启动时加载,新会话自动可用。脚本则是`python <script>.py <args>`一句命令。

[[cc-vision-mcp-setup]] [[skill-hub-manager-wsl-group]]
