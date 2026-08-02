---
decayType: decision
---
# ccswitch 流式断流修复 + 看门狗 V3 retry-after

> 2026-07-29 ZCode. 调讯飞两处稳定性补丁, 都在 101 服务器.

## 根因(为何 Codex 频繁报 stream disconnected 而 ZCode 直连稳定)
ZCode 用 Vercel AI SDK, 直连讯飞 MaaS(Anthropic 协议原生), maxRetries=2 指数退避, 网络错误强制重试, 503 不重试直接抛.
Codex 走 `Codex(Responses)→ccswitch(协议转换)→看门狗V3(Messages)→讯飞` 三层链路, 断流根因在 ccswitch:
流式请求半途上游断开/超时, proxyReq.on('error) 无条件 writeHead(502), 但流式分支已 writeHead(200)+SSE 写入中 → headers 已发送, writeHead 抛错被吞, Codex 看到裸 stream 断开无 response.failed.

## 补丁1: 看门狗V3 尊重 retry-after (dongfeng1-adapter-proxy-v3.js, 15722)
- makeUpstreamRequest 错误分支存 e.responseHeaders
- 新增 getRetryDelayMs(err, defaultMs): 读 retry-after-ms/retry-after, 取 min(讯飞要求, GRAB_RETRY_MS=1000)
- 重试间隔改用该函数, 命中时打 RETRY_AFTER 日志
- bak: dongfeng1-adapter-proxy-v3.js.bak-20260729-retryafter

## 补丁2: ccswitch 流式断流收尾 (ccswitch-adapter-proxy.js, 15723)
- 流式分支记 activeConverter, 外层 error 能拿到
- proxyReq.on('error) 区分: 流式 headersSent→走 _onUpstreamError 发 response.failed SSE; 否则才 writeHead(502)
- proxyRes 加 on('close) 兜底 socket reset 不触发 end/error
- 超时 destroy 前清心跳
- bak: ccswitch-adapter-proxy.js.bak-20260729-streamfix

## 验证
看门狗: node --check OK + 重启 + ping→pong HTTP200.
ccswitch: node --check OK + 重启 + 流式 hello world 全链路 response.created→response.completed 正常.

## 启示
ZCode 稳不靠重连, 靠协议直连无中间层 + keep-alive + 报错不卡死. 要让 Codex 稳, 关键是中间转换层(ccswitch)的断流收尾, 不是看门狗够不够猛.
