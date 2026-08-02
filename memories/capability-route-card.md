---
decayType: derived
---
# 能力路由卡 (Capability Route Card)

> 本卡由 SessionStart hook 注入每次会话开头。模型遇到下方场景，**直接用对应工具/skill，不要自己摸索、不要问主人"用什么"**。工具不存在或失败才 fallback 下一档。

## 网络搜索 (实时信息/查资料/事实核查)
- **通用网页查询** → Tavily MCP (`mcp__tavily__*`) — 首选，AI优化摘要质量最高
- **垂直领域**(金融/学术/法律/IP/CVE/DOI/医疗/code) 或 **多意图批量查询** → `anysearch` skill (`python <skill_dir>/scripts/anysearch_cli.py`) — 先 `get_sub_domains` 再 `search --sub_domain`；多问用 `batch_search`
- **整页正文提取** → anysearch `extract <url>` 或 Tavily extract
- Tavily 配额耗尽 → fallback anysearch → fallback DuckDuckGo MCP
- ⚠️ 精确查询**不要三套并行**，单引擎就够；只有多意图才 batch_search 并行

## 文件查找 (找文件/定位路径)
- **全盘找文件/按名查路径** → `everything-search` skill — 比 Glob/dir 快145倍，支持9盘符
- 项目内代码符号/调用链 → CodeGraph MCP (`codegraph_explore/search/callers`)，有 .codegraph/ 目录的项目必用
- 简单项目内 glob/grep → 内置 Glob/Grep 工具

## 浏览器自动化 (开网页/登录/爬取/多店铺/填表/验证码)
- **网页操作/填表/滑块验证码/穿透iframe** → `browserclaw-bridge` skill
- 整站批量抓取/爬取 → firecrawl MCP (Win CC)
- 截图/E2E → playwright MCP / chrome-devtools MCP

## 图片/截图识别 (看截图/OCR/分析图片)
- **用户说"看截图""看这张图"** → `see-screenshot` skill (统一入口，默认OCR、含"描述/分析"走图像理解)
- **纯提取文字** → `ocr-image` skill
- **理解图片内容/物体/场景** → `analyze-image` skill
- ⚠️ 不要重复调多个视觉 skill，see-screenshot 会自动分流

## 记忆与任务管理
- **查历史经验/教训/配置** → `shared-memory` skill 读 `I:\.hermes\memories\`，先扫 MEMORY.md/INDEX.md 关键词
- **任务进度/看板/接续中断任务** → `tasktree-board` skill (语音"任务数/任务束/任务树"均指它)，后端 9122 端口
- **抖音链接分析** → `douyin-one-click-pipeline` skill (v.douyin.com 自动触发)
- **创造性工作前/写代码前** → `brainstorming` + `test-driven-development` skill
- **声称完成前** → `verification-before-completion` skill
- **调试bug** → `systematic-debugging` skill

## 铁律
- 遇到任务**先检查有没有匹配的 skill**，哪怕1%可能也要查（用 `find-skills` 或看本卡）
- 记忆里存的要主动扫描，不要等主人提醒
- skill 调用失败先看是不是编码问题(UTF-16/BOM)，见 `skill-utf16-silent-failure` 记忆
