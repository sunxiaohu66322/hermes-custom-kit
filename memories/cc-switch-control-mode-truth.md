---
name: cc-switch-control-mode-truth
description: "cc-switch真相—本地Axum代理监听15721+改客户端config双管齐下;Codex Desktop已接入(2026-07-19);讯飞v2要xopglm52原生ID;failover放弃"
created: 2026-07-18
updated: 2026-07-19
status: active
source: claude_code
tags: [cc-switch, architecture, xfyun, v2, auth, failover, coordinator, codex]
decayType: decision
---

## cc-switch 真相（2026-07-19 终版，纠正 7-18 "不监听端口" 的误判）

> 7-18 写的"cc-switch 不监听端口、只改配置文件"是**错的**。源码研读 + 实测推翻：cc-switch **有**本地代理。下面是纠正后的真相。

### 1. cc-switch 工作方式 = 本地代理 + 改写 config 双管齐下
cc-switch.exe 跑一个 **Axum 代理，监听 `127.0.0.1:15721`**（实测 PID 占着 15721，直连返回 PONG，铁证）。
- **接管（takeover）激活时**，把 Codex 的 `~/.codex/config.toml` 改成：
  - `base_url = "http://127.0.0.1:15721/v1"`
  - `experimental_bearer_token = "PROXY_MANAGED"`（占位符，真实 key 由代理注入）
- Codex 发 `Bearer PROXY_MANAGED` → 代理从 SQLite `providers` 表读真实 key → 替换成 `Bearer <真key>` 转发上游
- Codex 用 OpenAI Responses API（`/v1/responses`, `wire_api=responses`）。代理按 provider 的 `meta.apiFormat` 决定转换：
  - `openai_chat` → 转成 `/v1/chat/completions`（讯飞 v2 认）
  - `anthropic` → 转 Anthropic 格式，x-api-key 头
  - `native_responses` → 透传
- **热切换在接管模式下只改代理路由目标，不改 config.toml**（base_url 一直是 15721）
- **关键判定**：cc-switch 靠 `experimental_bearer_token == "PROXY_MANAGED"` 判断"是否已接管"，**不靠端口匹配**。所以若 base_url 被手动改到别的端口但占位符还在，cc-switch 会误判"接管正常"，实际流量没进代理——**这正是 7-19 修的 bug**（见下方）。

源码关键文件（cc-switch 仓库内）：
- `src-tauri/src/proxy/server.rs`（代理 server，默认 15721）
- `src-tauri/src/proxy/forwarder.rs`（转发 + auth 注入）
- `src-tauri/src/proxy/providers/codex.rs`（Codex 上游适配）
- `src-tauri/src/codex_config.rs`（`CODEX_PROXY_AUTH_PLACEHOLDER="PROXY_MANAGED"`）
- `src-tauri/src/services/proxy.rs`（`takeover_live_configs`、`is_codex_live_taken_over`）

### 2. 讯飞两个端点的鉴权差异（关键！）
- **/anthropic 端点**（anthropic 协议）：讯飞 appid:secret 需 **HMAC 签名**，直接发原始 key → `HMAC secret key does not match` / 403。**只有 v3 看门狗会签名**。所以走 /anthropic 必须经 v3。
- **/v2 端点**（openai chat 协议）：`Authorization: Bearer <完整appid:secret key>` ✅ 能用。但 **model 必须用讯飞原生 ID `xopglm52`**，不能用别名 `glm-5.2`（报 `PathDomainError: Model Not Found`）。
- 注：讯飞 v2 偶发返回 `429 authorization failed`（瞬时，重试即 200），不是 key 坏，别误判。

### 3. 端口分工（2026-07-19，Codex Desktop 已接入 cc-switch）
```
Windows端:
├─ cc-switch.exe 代理 监听 127.0.0.1:15721 (PID 占用,转发讯飞)
├─ Codex Desktop → config.toml base_url=15721 + bearer=PROXY_MANAGED → cc-switch 代理 → 讯飞/v2/chat/completions (apiFormat=openai_chat 自动转)
├─ CC二号/Hermes主控/辅助小工 → 127.0.0.1:15723(portproxy) → WSL v3(15722) → 讯飞/anthropic
└─ netsh portproxy: 0.0.0.0:25721→15721 (WSL备用反代cc-switch,保留)

WSL端(独立于cc-switch,cc-switch挂了也跑):
├─ v3看门狗(15722) → 讯飞/anthropic(HMAC签名) ← WSL codex 走这里直连
├─ ccswitch-adapter(15723) responses→anthropic 转换(对WSL codex无用,Windows改走15721后对Windows也无用,保留未删)
└─ WSL codex config base_url 虽写15723,实际走15722(不动)

已删(7-19): netsh portproxy 127.0.0.1:15723→15724 (曾劫持Codex Desktop到错node)、0.0.0.0:25722→15724 (旧WSL残留)
```

### 4. failover 放弃（主人 2026-07-18 定）
记忆 cc-switch-failover-fix 反复翻车。主人决定：failover 全关（proxy_config.auto_failover_enabled=0），每个 Coordinator 能跑就行，不行主人手动切。

### 5. 关键改动清单
- cc-switch db: claude/claude-desktop provider 的 ANTHROPIC_BASE_URL 讯飞直连→`http://127.0.0.1:15723`(v3 portproxy)
- Windows CC二号 settings.json: base_url → 127.0.0.1:15723
- Windows Codex Desktop config.toml（7-19 改）: `base_url=http://127.0.0.1:15721/v1`（→cc-switch代理，非讯飞直连）+ `wire_api=responses` + `experimental_bearer_token=PROXY_MANAGED` + `model=xopglm52`。备份 `config.toml.bak-pre-15721fix-20260719`
- Hermes config.yaml: 主推理+auxiliary全走 custom:wsl-v3(经portproxy15723)
- netsh portproxy: 127.0.0.1:15723 → WSL_IP:15722 + 防火墙规则(WSL子网172.30/16入站15722/15723)

### 5b. 7-19 Codex Desktop 接入 cc-switch 修复记录
- **bug**：Codex Desktop config.toml base_url 写成 15723（应为 15721），`experimental_bearer_token=PROXY_MANAGED` 占位符在 → cc-switch 误判"接管正常"不重写 → 流量被 netsh portproxy 15723→15724 劫持到错 node，GUI 切 provider 全空转。
- **修复**：①config.toml base_url 15723→15721；②删 netsh portproxy `127.0.0.1:15723→15724` 和 `0.0.0.0:25722→15724`（保留 `0.0.0.0:25721→15721`）。
- **验证**：直连 15721 返回 PONG（200），日志确认转发 `https://maas-coding-api.../v2/chat/completions`（apiFormat=openai_chat 转换生效）。
- **未做（留给主人）**：重启 Codex Desktop 实发消息验证、GUI 热切换切 deepseek 再切回验证。
- **不动**：WSL codex 仍走 15722 直连 v3 看门狗（主人确认）。

### 6. 改 cc-switch.db 的安全方式
WSL 跨 NTFS 改必 disk I/O error（记忆铁律）。安全方式：**Windows 原生 Python（C:\Python311\python.exe）+ 先 Stop-Process cc-switch 释放锁 + 改完重启 cc-switch**。备份 db 再改。

### 相关
- [[cc-switch-failover-fix]] failover翻车历史
- [[cc-hermes-link-repartition-20260718]] 链路归位架构
- [[cc-wsl-adapter-v3-grab-reconnect]] v3签名+抢占

### 7. apiFormat vs base_url 必须匹配（2026-07-23 踩坑）

主人把 codex provider 的 `base_url` 从 `/v2` 改成 `/v1/responses`，想用 Responses API 直连。但 `meta.apiFormat` 还是 `openai_chat`，导致 CC Switch 追加 `/chat/completions` → 实际请求 `/v1/responses/chat/completions` → 404。

**路由规则（从 cc-switch.exe strings 反编译确认）**：
| apiFormat | CC Switch 追加后缀 | base_url 应设为 |
|-----------|-------------------|----------------|
| `openai_chat` | `/chat/completions` | `.../v2`（讯飞 chat 端点） |
| `openai_responses` | `/responses` | `.../v1`（讯飞 responses 端点） |
| `anthropic_messages` | `/messages` | 讯飞 /anthropic（需 HMAC 签名，走 v3） |

**修复**：同时改两个字段——`base_url` 改成 `/v1` + `apiFormat` 改成 `openai_responses`。CC Switch 透传 Responses API 请求到 `.../v1/responses`，无需格式转换。

**教训**：改 `base_url` 时必须同步检查 `meta.apiFormat`。两者是配对的，单独改一个必崩。CC Switch UI 改 base_url 时不会自动调 apiFormat。

**直接改 db 注意**：必须用 Windows 原生 Python（`/mnt/c/Python311/python.exe`），先 `taskkill` cc-switch.exe 释放 db 锁，改完重启。WSL 跨 NTFS 直接写会 disk I/O error。重启时注意用对版本的 exe（F 盘 v3.18.0，不是 D 盘旧版 v3.16.5，旧版 schema 不兼容会崩）。

### 7. apiFormat 与 base_url 必须匹配（2026-07-23 踩坑）

**场景**：主人把讯飞 codex provider 的 base_url 从 `/v2` 改成 `/v1/responses`（想用 Responses API 直连），但没改 `apiFormat`（还是 `openai_chat`）。

**CC Switch 路由表**（从 cc-switch.exe strings 确认）：
| apiFormat | CC Switch 追加到 base_url 的后缀 |
|-----------|----------------------------------|
| `openai_chat` | `/chat/completions` |
| `openai_responses` | `/responses` |
| `anthropic_messages` | `/messages` (Anthropic 格式) |

**结果**：`openai_chat` + `base_url=.../v1/responses` → CC Switch 追加 `/chat/completions` → `.../v1/responses/chat/completions` → 404。

**正确配置（用 Responses API 直连讯飞）**：
- `base_url = "https://maas-coding-api.cn-huabei-1.xf-yun.com/v1"`（停在版本号）
- `apiFormat = "openai_responses"`（CC Switch 追加 `/responses`）
- 实际请求：`.../v1/responses` ✅

**结论**：改 base_url 时必须同步检查 apiFormat。base_url 停在版本号（`/v1` 或 `/v2`），后缀路径由 apiFormat 决定。

**修改方法**：直接改 cc-switch.db 的 providers 表 settings_config（JSON 里的 config 字段，TOML 格式字符串）+ proxy_live_backup 表 original_config。改完必须重启 cc-switch.exe（kill + 重启）。注意 cc-switch.exe v3.16.5 读 v16 schema 会崩（Integer -1 out of range），用 F 盘的 v3.18.0 正常。
