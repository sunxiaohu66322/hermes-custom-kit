---
decayType: invariant
---
# 模型分配(2026-07-14 三层版)

## 只用东风二号 (othersapi.com) — 一个通道，多模型

| 层 | 模型 | 用途 |
|----|------|------|
| T1 强推理 | glm-5.2 | 主对话/AI工厂主力/CC主模型/Codex主模型 |
| T2 快速理解 | deepseek-v4-flash | 压缩/fallback/web_extract/curator/memory_manager/CC压缩/Codex压缩 |
| T3 超轻量 | step-3.5-flash | mcp/title/skills_hub/approval/PM/flush/goal_judge |
| 编码专用 | kimi-k2.7-code | coder_worker |

## 已废弃(不用了)

- 东风三号(biancheng): 单线程，已弃
- 讯飞一号(xfyun1): 已弃
- 讯飞二号(xfyun2): 已弃
- CC Switch relay: 已弃

## 分配

- Hermes主对话/推理: glm-5.2
- delegation: glm-5.2
- AI工厂: lead/dev/reviewer=glm-5.2, coder_worker=kimi-k2.7-code, PM=step-3.5-flash, memory_mgr=deepseek-v4-flash
- tester: codex(codex-lane)
- 压缩: deepseek-v4-flash
- 杂活(mcp/title/etc): step-3.5-flash
- fallback: deepseek-v4-flash

## CC Switch

- Claude: 东风2号(主=glm-5.2, 压缩=deepseek-v4-flash via HAIKU)
- Codex: 东风2#(主=glm-5.2, 压缩=deepseek-v4-flash via model_small)
- Claude Desktop: 东风2#(haiku route=deepseek-v4-flash)
- 讯飞一号: 已删除

## API

- 东风二号: ${DONGFENG2_BASE_URL} / ${DONGFENG2_API_KEY}
- 可用模型: glm-5.2, deepseek-v4-flash, deepseek-v4-pro, step-3.5-flash, step-3.7-flash, kimi-k2.7-code, kimi-k2.6, qwen3.7-max, minimax-m3 等
