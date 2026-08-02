---
name: cc-switch-env-var-conflict
description: "cc-switch弹'环境变量冲突'根因=注册表用户级OPENAI_API_KEY游离值劫持Codex CLI(优先级>auth.json);2026-07-20删除解决"
created: 2026-07-20
updated: 2026-07-20
status: active
source: codex
tags: [cc-switch, codex, openai-api-key, env-var, auth, hijack, registry]
decayType: decision
---

## 现象
cc-switch 启动弹"检测到系统环境变量冲突，OPENAI_API_KEY 可能覆盖配置"。

## 根因
注册表 `HKCU\Environment\OPENAI_API_KEY` 有游离值 `sk-TNb5miWe44...`（非讯飞key，非cc-switch任何provider的key，配置文件里查无出处，疑似主人早期手动设或某安装包残留）。
- cc-switch 所有 codex/claude provider 用讯飞 key `API_KEY_REDACTED`
- Codex CLI 启动时**环境变量 OPENAI_API_KEY 优先级 > ~/.codex/auth.json**
- → CLI 会用 sk-TNb5 连讯飞 v2，必然 401；cc-switch 接管（auth.json=PROXY_MANAGED 或真key）被环境变量盖掉

## 处理（2026-07-20）
1. 备份原值 → `C:\Users\Administrator\.codex\OPENAI_API_KEY.reg.bak-20260720_040154.txt`
2. 删 HKCU\Environment + HKLM 的 OPENAI_API_KEY（reg delete + Add-Type SendMessageTimeout HWND_BROADCAST WM_SETTINGCHANGE 广播）
3. 重启 explorer.exe（刷新桌面环境，旧进程继承的脏值清掉）
4. 从 Task Scheduler 服务重启 cc-switch（schtasks 一次性任务，不继承用户桌面脏环境）→ 新 cc-switch 进程读到 OPENAI_API_KEY 为空 ✅
5. 端到端验证 15721/claude-desktop/v1/messages 返回 200 PONG model=xopglm52 ✅

## 避坑
- **删注册表环境变量后，已运行进程仍带旧值**（explorer 及其子进程继承旧环境）。必须重启 explorer 或从 Task Scheduler 服务启新进程才读到干净值。Start-Process 从当前脏 shell 启动不行。
- **WSL bash 调 PowerShell 的 $ 污染**：bash 把 PowerShell 命令里的 `$env:VAR`、`$PID` 当 bash 变量展开。解法：用单引号 heredoc（`<< 'EOF'`）写 .ps1 文件再 `powershell -File`，或用 schtasks 跑一次性任务。
- **reg.exe 不在 WSL PATH**（appendWindowsPath=false），用全路径 `/mnt/c/Windows/System32/reg.exe`。

## 验证 cc-switch 进程读到干净环境
PowerShell：`[Environment]::GetEnvironmentVariable('OPENAI_API_KEY','User')` + `'Machine'` 都空 = 注册表干净。
查 cc-switch 进程环境：用 schtasks 跑 `python -c "import os;print(os.environ.get('OPENAI_API_KEY',''))"` → 空 = 干净。
