---
name: cc-codex-watchdog-shared-v3
description: "Codex看门狗已对齐—ccswitch转发到v3共享抢占重连,不是Codex没看门狗"
created: 2026-07-17
updated: 2026-07-17
status: active
source: claude_code
tags: [codex, watchdog, v3, ccswitch, xfyun, grab-reconnect]
decayType: decision
---

## Codex 看门狗共享架构（别再误判 Codex 没看门狗）

**误判点**：看到 Codex 走 ccswitch(15721) 而非直连 v3(15722)，会以为 Codex 没有抢占重连保护。

**真相**：ccswitch 适配器（`/home/simon/ccswitch-adapter-proxy.js`）后端写死指向 v3(15722)：
```
Codex → ccswitch(15721, Responses→Messages转换) → v3看门狗(15722, 抢占重连) → 讯飞一号
```
- ccswitch 第 9-10 行：`UPSTREAM_HOST=127.0.0.1, UPSTREAM_PORT=15722`
- 第 13 行：`UPSTREAM_MODEL=xopglm52`（对齐 v3 主模型）
- 第 519 行：model 为空或 `glm-5.2` 时覆盖成 xopglm52，其他原样透传

**所以 Codex 断线由 v3 统一兜住，和 CC 一样有 1 秒固定抢占重连。** 不需要给 Codex 单独做 responses 版 v3。

**验证数据**（2026-07-17 19:21）：
- v3 stats: total=292 success=280 failed=55 grab_retries_total=982
- 这 982 次抢占重连是 CC + Codex 共享的，两个 agent 的请求都过 15722 被 v3 守护
- curl 实测 ccswitch(15721) 传 glm-5.2 返回 xopglm52 正常

## model 名的坑

- v3 model_map 只有 `glm-5.2→xopglm52` 和 claude-* 系列
- 写 `xopglm51` 或 `glm-5.1` 进 v3 → 不在 map 里 → v3 用 primary_model(xopglm52) 兜底
- **结果：在当前 v3+ccswitch 架构下，Codex 实际跑的都是 xopglm52（5.2 底座），config.toml 写啥 model 名都被 v3 统一成 xopglm52**
- 主人 2026-07-17 定：WSL Codex=glm-5.2，Windows Codex=glm-5.1（语义区分，但实际都走 v3=5.2 底座，除非 Windows 端绕过 v3 直连讯飞 xopglm51）

## 相关
- [[cc-wsl-adapter-v3-grab-reconnect]] v3 适配器本体
- [[cc-wsl-ai-factory-dual-track]] 双轨架构
