---
name: cc-session-stop-summary-hook
description: CC会话结束总结+列会话ID+任务树日志 双端(Win+WSL) Stop hook
created: 2026-07-13
updated: 2026-07-17
status: active
source: claude_code
tags: [claude-code, stop-hook, session-summary, cc-switch, wsl, task-tree-log]
decayType: decision
---

## [session-stop-summary-hook] CC会话结束总结+任务树日志 双端补齐(2026-07-17)

### 现状(2026-07-17 修复后)
- **Win端**: hook 注册在 `C:\Users\Administrator\.claude\settings.local.json`(不是settings.json!)。原因: cc-switch 持续覆盖 settings.json 删 hooks(实测19:04又被删一次),但**cc-switch不碰settings.local.json**(mtime证明)。remind.py 路径已改自适应(`HERMES_MEMORIES_DIR`/`HERMES_VALIDATOR` 环境变量,默认I盘)。
- **WSL端**: `~/.claude/hooks/session-stop-summary.py`(新建,独立脚本)+ `~/.claude/settings.json` 注册 `Stop`→该脚本(WSL无cc-switch,settings.json安全)。已实测通过。

### ⚠️ 关键避坑: Win端hook必须放 settings.local.json
- cc-switch(Rust exe,端口15721) 会**反复覆盖** `~/.claude/settings.json`,每次切provider就删掉hooks字段(实测2026-07-17 19:04被删)。
- `settings.local.json` cc-switch**不动**(主人手动维护,稳定)。Claude Code 合并所有settings层级,local.json里的hooks一样生效。
- ❌ 别再把hook加到settings.json → 被cc-switch删,白干
- ✅ hook加到settings.local.json → 永久存活
- 备选防覆盖: `claude-config-lock.ps1`(ACL锁,Everyone只读),但会让cc-switch写失败报错,不如local.json干净

### WSL hook 脚本做的事(独立,不依赖Win remind.py)
1. 读stdin JSON(session_id/transcript_path/cwd)
2. O(n)扫transcript: last_user/last_asst/tool_calls + result:/needs input:/failed: 行 + TodoWrite任务结构
3. 会话总结→`~/.claude/session-data/<date>-<shortid>.md`(stderr输出,列最近10会话ID+`<-- 本次`)
4. **任务树日志**→`F:\Users\Administrator\Desktop\对话任务日志\对话任务日志_<YYYYMMDD>.md`(总任务/支线/进度,不存在则建frontmatter)
5. 全程try/except,exit 0 不阻断,stop_hook_active防递归

### 历史根因(2026-07-13 记录,仍有效)
- 触发: 以为"Ctrl+C自动总结+列对话+显示会话ID"挂在101上;或Stop hook被cc-switch覆盖丢失
- 判断: 不在101。cc-switch(端口15721)会覆盖settings.json删掉独立hook
- 行动(旧): summary逻辑曾内嵌remind.py的`_run_session_summary()`
- 避坑:
  - ⚠️ Win端settings.json的Stop hook**可能再次被cc-switch覆盖**(2026-07-17已重新写回,若再丢需做锁,单独立项)
  - ❌ 找此功能翻101 → 本机hook,与Hermes Gateway无关
  - ❌ WSL不能用Win的remind.py(写死I盘+Windows python路径),必须用独立WSL脚本

### 验证命令(WSL,可复跑)
```
echo '{"session_id":"test","transcript_path":"/home/simon/.claude/projects/-mnt-c-WINDOWS-system32/<uuid>.jsonl","cwd":"/mnt/c/WINDOWS/system32"}' | python3 ~/.claude/hooks/session-stop-summary.py
```
预期: stderr出总结+`~/.claude/session-data/`生md+`F:\...\对话任务日志_<日期>.md`追加段。

### 不做(本次范围外)
- TaskTreeBoard/TickTick项目重部署(主人未选,单独立项)
- Win端SessionStart记忆注入hook(分类器拦截,需主人明确要才加)
- cc-switch防覆盖锁(YAGNI,若再被覆盖再立项)

