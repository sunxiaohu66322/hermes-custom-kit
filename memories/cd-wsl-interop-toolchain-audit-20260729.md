---
name: cd-wsl-interop-toolchain-audit-20260729
description: WSL控制Windows工具链全面排查 — 修复appendWindowsPath不生效(三处PATH硬编码)+安装原生pwsh7.6.4+补装Linux工具
metadata:
  type: project
  writer: 墨工(CD)
  date: 2026-07-29
tags: [wsl, interop, powershell, path, windows, toolchain, audit]
decayType: derived
---

# WSL → Windows 控制工具链排查 (2026-07-29)

## 问题
主人发现 WSL 里没有 powershell.exe，要求全面排查 WSL 控制 Windows 所需工具链。

## 根因 (appendWindowsPath 不生效)

`.wslconfig` 设了 `appendWindowsPath = true`，WSL init 进程确实追加了 Windows 路径，但三个 shell 配置文件**硬编码覆盖**了 PATH：

1. **`.profile` 第 3 行**: `export PATH="$HOME/.npm-global/bin:$HOME/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"` — 纯 Linux 路径，Windows 路径全丢
2. **`.bashrc_noninteractive` 第 2 行**: 同样硬编码（Codex/Claude 非交互式 shell 读这个）
3. **`.bashrc` 第 120 行**: `export PATH=~/.local/bin:~/.npm-global/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/snap/bin` — 再次覆盖

### 修复
三个文件都在 PATH 设置后追加了 Windows 工具路径循环：
```bash
for _p in "/mnt/c/Windows/System32" "/mnt/c/Windows/System32/WindowsPowerShell/v1.0" "/mnt/c/Windows" "/mnt/c/Program Files/PowerShell/7" "/mnt/c/Program Files/7-Zip" "/mnt/c/Python311" "/mnt/c/Program Files/nodejs" "/mnt/j/Git/cmd" "/mnt/e/Program Files/Everything" "/mnt/e/SimonApp/tools/AutoHotkey" "/mnt/c/Windows/System32/wbem"; do
  [ -d "$_p" ] && _WP="${_WP:+$_WP:}$_p"
done
[ -n "$_WP" ] && export PATH="$PATH:$_WP"
unset _p _WP
```

`.bashrc` 的补丁放在 non-interactive guard (`case $- in *i*) ;; *) return;;`) **之前**，确保非交互式 shell 也能用。

## 修复清单

| 项目 | 修复前 | 修复后 |
|------|--------|--------|
| PowerShell (WSL原生) | ❌ 无 | ✅ pwsh 7.6.4 (/usr/bin/pwsh) + powershell 软链 |
| powershell.exe 短命令 | ❌ not found | ✅ 直接可用 |
| cmd.exe 短命令 | ❌ not found | ✅ 直接可用 |
| reg.exe/sc.exe/tasklist.exe | ❌ 需完整路径 | ✅ 短命令可用 |
| es.exe (Everything CLI) | ❌ 需完整路径 | ✅ 短命令可用 |
| 7z.exe | ❌ 需完整路径 | ✅ 短命令可用 |
| AutoHotkey.exe | ❌ 需完整路径 | ✅ 短命令可用 |
| zip (Linux) | ❌ 未装 | ✅ 已装 |
| ifconfig/route/netstat | ❌ 未装 | ✅ net-tools 已装 |
| traceroute | ❌ 未装 | ✅ 已装 |
| inotifywait | ❌ 未装 | ✅ inotify-tools 已装 |

## 确认缺失（不影响日常）

- **winget**: WindowsApps 里没有，用 .msi/.exe 直接安装代替
- **nircmd**: 未装，用 PowerShell + Win32 API 代替
- **dotnet SDK**: 未装，WSL 侧一般不需要
- **AutoHotkey v2**: 只有 v1 (E:\SimonApp\tools\AutoHotkey\AutoHotkey.exe)，v1 够用

## Everything 搜索状态
- 主程序: E:\Program Files\Everything\Everything.exe (v1.4.1)
- CLI: es.exe (v1.1.0.28) ✅
- 服务: Running ✅
- DB: ~100MB
- HTTP API: **未启用** (ini: http_server_enabled=0)
- ⚠️ AGENTS.md 写的端口 54322 不对，实际 HTTP 未启用，FTP 端口 21 开放

## interop 避坑（来自历史记忆）
1. WSL 调 Windows GUI: 路径必须用 `C:\...` 格式，不能用 `/mnt/c/...`
2. NSSM restart 不可信，必须 Get-Process 验证
3. clip.exe 可用 (WSL→Windows 剪贴板)，反向需 PowerShell Get-Clipboard
4. WSL 调 .exe 偶发 "Exec format error" → binfmt_misc WSLInterop 需重新注册
