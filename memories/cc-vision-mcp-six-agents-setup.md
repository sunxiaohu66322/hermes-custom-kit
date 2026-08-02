---
name: cc-vision-mcp-six-agents-setup
description: 看截图技能(vision-mcp)在6家agent的配置位置和启用状态，提到看截图走see_screenshot工具的完整链路
created: 2026-07-12
updated: 2026-07-12
status: active
source: claude_code
tags: [vision, ocr, mcp, six-agents, config]
decayType: invariant
---

## 触发
主人要让6个code agent提到"看截图"就走本地Ollama视觉模型识别图片的流程，要求完全调通。

## 判断
看截图技能链路 = SKILL.md(see-screenshot/analyze-image/ocr-image/ditto-screenshot) → vision-mcp MCP server → vision_mcp.py → llama-server 8898 (Unlimited-OCR GGUF，基于PaddleOCR训练，主人说的"百度模型"就是这个) + RapidOCR降级(CPU)。

## 行动(已完成)
6家agent的vision-mcp配置位置(每家格式不同):
- ZCode: `F:\Users\Administrator\.zcode\v2\config.json` → mcp.vision-mcp (已enabled:true)
- OpenClaw: `F:\Users\Administrator\.openclaw\openclaw.json` → mcpServers.vision-mcp (已配)
- Hermes: `F:\Users\Administrator\.hermes\config.yaml` → mcp_servers.vision-mcp (2026-07-12 改 enabled:false→true)
- Claude Code: `F:\Users\Administrator\.claude.json` → mcpServers.vision-mcp (2026-07-12 新增)
- Codex: `F:\Users\Administrator\.codex\config.toml` → [mcp_servers.vision-mcp] (2026-07-12 新增)
- TRaE: `F:\Users\Administrator\.trae-cn\mcp_config.json` → mcpServers.vision-mcp (2026-07-12 新增)

看图技能文件位置:
- 母本: `D:\Users\Administrator\.claude\skills\` (see-screenshot/analyze-image/ocr-image/ditto-screenshot)
- zcode: `.zcode\skills\` 下软链指向母本(2026-07-12补齐4个)
- trae: `.trae-cn\skills\` (2026-07-12补see-screenshot,其他3个已有)
- claude/codex/openclaw/hermes: 各自skills目录已有

## 避坑
- 后端是 llama-server 8898(Unlimited-OCR)，不是 ollama 11434。SKILL.md曾误写11434/8899，2026-07-12已修正为8898
- vision_mcp.py首次调用会自动拉起llama-server(8898)，不需手工起ollama
- TRaE真实配置目录是 `.trae-cn` 不是 `.trae`(后者空)
- 主人说的"百度模型"= Unlimited-OCR(基于PaddleOCR训练)，不是ollama里的模型
- ollama 11434里的qwen2.5vl:3b/minicpm-v 不被看截图技能使用

## 验证(2026-07-12通过)
- 6家配置文件语法全合法
- MCP stdio握手+tools/list正常，3工具(ocr_image/analyze_image/see_screenshot)都注册
- see_screenshot实测: 文字型截图走OCR正确识别文字；RapidOCR降级路径秒回

## 详情->
vision_mcp.py: F:\vision-models\vision_mcp.py
llama-server: F:\vision-models\llama-cpp-bin\llama-server.exe -m Unlimited-OCR-Q5_K_M.gguf --port 8898
