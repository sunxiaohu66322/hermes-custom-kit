---
name: cc-switch-codex-launch-appid
description: Codex 桌面版启动报"系统找不到指定的文件"——AppId 必须是 !App 不是 !Codex;FO-005虚假警报
created: 2026-07-14
updated: 2026-07-14
status: active
source: claude_code
tags: [cc-switch, codex, msix, appx, launch, appid]
decayType: decision
---

## 症状

主人报"在 cc switch 里点了重装没装好"。Codex 桌面版 `shell:AppsFolder\OpenAI.Codex_2p2nqsd0c76g0!Codex` 启动报 `系统找不到指定的文件`,cc-switch.log 大量刷 `[claude-desktop] [FO-005] 未配置供应商` 让人误以为安装坏了。

## 根因

1. **AppId 写错**：MSIX manifest 里 `<Application Id="App">`,真实启动串 = `shell:AppsFolder\OpenAI.Codex_2p2nqsd0c76g0!App`,**不是** `!Codex`。`!Codex` 触发"系统找不到指定的文件"假错误,看起来像没装好。
2. Executable 名是 `app/ChatGPT.exe`(OpenAI 把 ChatGPT 桌面版改名 Codex 的遗留),进程名 `ChatGPT.exe`(主+webview 渲染) + `codex.exe`(CLI 内核)。**别按 ChatGPT.exe 进程名误判为 ChatGPT 桌面版**。
3. **`[claude-desktop] [FO-005]` 警告是虚假警报**：cc-switch 的 `restore_live_configs()` 不遍历 ClaudeDesktop(设计限制,见 [[cc-switch-claude-desktop]]),claude-desktop 实际走独立 15722 js 代理(NSSM 服务 `CloudDesktopProxy`),不走 15721。FO-005 刷屏不影响实际功能。

## 修法

```powershell
# 正确启动 Codex 桌面版 MSIX
Start-Process 'shell:AppsFolder\OpenAI.Codex_2p2nqsd0c76g0!App'

# 验证拉起
Get-Process | Where-Object { $_.Path -match 'OpenAI.Codex' }
# 应看到 N 个 ChatGPT.exe + 1 个 codex.exe
```

## 真实启动状态查询

```powershell
# MSIX 注册状态(Status=Ok, Registered=True 即正常)
$pkg = Get-AppxPackage -Name 'OpenAI.Codex'
$pkg.Status           # Ok
$pkg.PackageFullName  # OpenAI.Codex_26.707.9981.0_x64__2p2nqsd0c76g0

# 真实 AppId(从 manifest 读)
[xml]$m = Get-Content (Join-Path $pkg.InstallLocation 'AppxManifest.xml')
$m.Package.Applications.Application.Id  # App
```

## 不要跑 `Remove-AppxPackage *ChatGPT*` 想"修" Codex

`*ChatGPT*` 通配**不会**匹配 `OpenAI.Codex` 包(包名不含 ChatGPT),但 exe 名是 ChatGPT.exe。这命令对 Codex 桌面版无影响,容易误判修好了/修坏了。

## 详情指针

- [[cc-switch-claude-desktop]] — claude-desktop 走 15722 js 代理不走 15721 的铁律 + FO-005 虚假警报根因
- [[cc-fix-ccswitch-created-at-type-mismatch]] — created_at TEXT/NULL 类型漂移曾致 cc-switch 启动 panic(本次 created_at 全 integer,无此风险;但 hermes/openclaw 10 条 NULL 暂未影响)
- db 真身：`G:/Users/Administrator/.cc-switch/cc-switch.db`(F盘jUNCTION,C盘独立但同内容)
- Codex 服务端点测试：`curl -X POST http://127.0.0.1:15721/v1/responses -H "Authorization: Bearer PROXY_MANAGED" -d '{"model":"glm-5.2",...}'` -> 200 OK model=glm-5.2 = 通
