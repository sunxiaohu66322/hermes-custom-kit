---
name: cc-codex-cli-400-websearch-tool-fix
description: "WSL Codex exec卡死根因—ccswitch把codex内置web_search tool当function转致讯飞400,修复=过滤非function tool"
created: 2026-07-17
updated: 2026-07-17
status: active
source: claude_code
tags: [codex, ccswitch, bug-fix, 400, web_search, tools, xfyun]
decayType: decision
---

## Codex CLI 卡死根因与修复（2026-07-17）

**症状**：WSL `codex exec` 启动正常（banner/session id 正常），发完请求卡等响应 90 秒不返回，exit 超时。但 curl 直测 ccswitch(15721) 流式 SSE 返回完整正常。

**排查路径**：
1. ss 抓 codex 网络连接 → 一度显示 0 连接，但加 `</dev/null` 后能看到 ccswitch 收到 STREAM 请求
2. v3 stats 的 `last_error` 暴露真因：`400 HTTP 400: 'name' is a required property - 'tools.13.function'`
3. 在 ccswitch `convertRequestToAnthropic` 加临时调试日志抓 codex 原始 tools → 抓到 14 个 tool
4. tools[13] = `{"type":"web_search","external_web_access":true}` —— **不是 function 类型**，是 OpenAI Responses API 内置 web_search tool

**根因**：ccswitch 的 tool 转换代码对**所有** tool 套用 `{name: tool.name, ...}`，遇到 `web_search` 这种非 function tool 时 `tool.name=undefined`，转出来一个没 name 的 function → 讯飞 `/anthropic/v1/messages` 报 400 `tools.13.function 缺 name` → v3 抢占重试 400 次也救不回（真 400 不是 503）→ codex 永远收不到响应卡死。

**修复**（`/home/simon/ccswitch-adapter-proxy.js` convertRequestToAnthropic 的 Handle tools 段）：
```js
messagesReq.tools = respReq.tools
  .filter(tool => tool.type === 'function')   // 跳过web_search/code_interpreter等内置tool
  .map(tool => {
    const fn = tool.function || tool;          // 兼容嵌套({function:{...}})和平铺({name,...})
    return { name: fn.name, description: fn.description || '', input_schema: fn.parameters || { type:'object', properties:{} } };
  })
  .filter(t => t.name);                        // 兜底丢没name的
```

**验证**：修复后 codex exec 8.8 秒正常返回"好"，连测 3 次稳定，v3 日志全 `[OK] status=200` 无新 400。

**关键教训**：
- codex 默认带 14 个 tool，其中 web_search 是内置非 function tool，转换器必须按 type 过滤
- v3 的 `last_error` 是排查 400 真因的金矿（讯飞错误信息直接说哪个 tool 缺什么）
- codex exec 卡死 ≠ 链路问题，curl 能通但 codex 卡，差异在 codex 发的 tools body

**重启命令**：`sudo systemctl restart ccswitch-codex-adapter`

**相关**：[[cc-codex-watchdog-shared-v3]] [[cc-wsl-adapter-v3-grab-reconnect]] [[cc-wsl-ai-factory-dual-track]]
