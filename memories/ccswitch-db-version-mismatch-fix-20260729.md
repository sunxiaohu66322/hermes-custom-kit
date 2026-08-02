---
name: ccswitch-db-version-mismatch-fix
description: CC Switch v3.18.0 打不开/升级死循环——数据库 user_version 过新导致启动拒绝
created: 2026-07-29
updated: 2026-07-29
status: active
source: codex-cli
tags: [cc-switch, tauri, sqlite, user_version, schema-mismatch, fix]
decayType: derived
---

# CC Switch 数据库 user_version 不匹配导致打不开

## 症状
CC Switch v3.18.0 打不开，弹窗提示"升级"，点了升级下载安装包后安装无效，循环。

## 根因
- Tauri 应用 CC Switch 的 SQLite 数据库 `cc-switch.db` 的 `PRAGMA user_version` 被升到了 **16**
- v3.18.0 的代码最多认 user_version 13（从备份验证：7月22日前都是 13）
- user_version=16 是 7月22日之后出现的（可能之前装过更新版或手动操作）
- 应用日志 `cc-switch.log` 明确报：`数据库版本过新（v16），引导用户在应用内升级应用`
- 应用检查 GitHub 更新 → 最新就是 v3.18.0 → 下载自己 → NSIS 安装同版本无效 → 死循环

## 修复
```sql
-- 备份后执行
PRAGMA user_version = 13;
```
数据库内容完全不变，只改 schema 版本号。修复后 v3.18.0 正常启动。

## 排查路径
1. exe strings 确认 FileVersion=3.18.0（已是最新）
2. crash.log 只有 v3.16.5 的旧崩溃（7月12日），无新崩溃
3. **关键**：`~/.cc-switch/logs/cc-switch.log` 最后几行有 `数据库版本过新（v16）` 警告
4. `PRAGMA user_version` 确认 =16，备份对比 =13

## 避坑
- Tauri 应用的 SQLite schema 版本号是 `PRAGMA user_version`，不是 settings 表里的值
- CC Switch 日志在 `~/.cc-switch/logs/cc-switch.log`（不是 crash.log）
- 升级 Tauri 应用前先备份 .db，版本回退时先查 user_version

## CC Switch 供应商配置结构（供后续操作参考）
- 数据库：`~/.cc-switch/cc-switch.db`（Windows: `F:\Users\Administrator\.cc-switch\`）
- providers 表关键字段：id, app_type, name, settings_config(JSON), meta(JSON), sort_index, is_current
- app_type 值：claude / claude-desktop / codex / gemini / opencode / openclaw / hermes
- settings_config 结构因 app_type 不同：
  - claude: `{"env":{"ANTHROPIC_BASE_URL":"...","ANTHROPIC_AUTH_TOKEN":"...","ANTHROPIC_DEFAULT_SONNET_MODEL":"..."}}`
  - claude-desktop: 同上 + meta 里 `claudeDesktopMode`/`claudeDesktopModelRoutes`
  - codex: `{"auth":{"OPENAI_API_KEY":"..."},"config":"model_provider=...\nbase_url=...\nwire_api=..."}`
