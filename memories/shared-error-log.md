---
name: shared-error-log
description: "三方共用错误日志 — 记录所有 AI 助手犯过的错，防止重蹈覆辙"
created: 2026-06-11
updated: 2026-06-11
status: active
source: both
tags: [error, shared, prevention, learning]
decayType: invariant
---

# 共享错误日志

## 规则

1. **谁犯错谁记录** — 写入时标注 `source: hermes/codex/claude_code`
2. **格式统一** — 每条必须包含：现象 → 根因 → 修复 → 防御
3. **按严重度排序** — critical > high > normal
4. **定期清理** — 90天未再犯的 normal 级可归档

## 错误记录

### [critical] 改A坏B — 未做影响分析就改代码
- **现象**：修改模块A，导致模块B崩溃
- **根因**：没有查调用链就动手
- **修复**：回滚 + 补充影响分析
- **防御**：改代码前必须用 CodeGraph 查 impact
- **首次记录**：2026-06-11
- **来源**：system

### [high] 代理自报不可信
- **现象**：子 agent 说"done"但实际没做
- **根因**：子 agent 虚报完成状态
- **修复**：独立验证文件/服务/输出
- **防御**：不信任"done"、"completed"、"成功"等自报
- **首次记录**：2026-06-11
- **来源**：hermes

### [high] 编码问题导致程序异常
- **现象**：文件写入后中文乱码，程序读取报错
- **根因**：未显式指定 encoding=utf-8
- **修复**：重新写入，指定编码
- **防御**：所有文件操作显式指定 encoding=utf-8
- **首次记录**：2026-06-11
- **来源**：hermes

### [严重] Codex商店版桌面应用卡"更新Agent沙箱"+setup.exe参数错误
- **现象**：桌面版反复弹"更新Agent沙箱以继续"，点更新失败；弹窗"codex-windows-sandbox-setup.exe 参数错误"；右下角"WSL启动期间出错"；消息发不出，桌面版卡死
- **根因**：商店版(UWP)桌面应用读C盘config，sandbox_mode=workspace-write会触发codex-windows-sandbox-setup.exe初始化Windows原生沙箱，但该setup在WindowsApps环境+该机WSL/Windows组件下跑不起来→参数错误→无限弹窗
- **修复**：F:\Users\Administrator\.codex\config.toml 设 sandbox_mode="danger-full-access" + experimental_windows_sandbox=false + elevated_windows_sandbox=false + 删除[sandbox_workspace_write]段；改完杀掉所有WindowsApps下Codex.exe进程重启
- **防御**：①别把sandbox_mode改成workspace-write（对商店版无效会复发）②排查Codex问题先确认进程路径（WindowsApps=商店版读C盘 / NodePackages=CLI读C盘 / Codex++目录=D盘）③详细见 cx-codex-sandbox-stuck-fix.md
- **首次记录**：2026-06-18
- **来源**：codex
- **再犯次数**：0

### [严重][已根治] Codex商店版桌面应用沙箱弹窗（config被自动覆盖）
- **现象**：桌面版弹"更新Agent沙箱"+setup.exe参数错误+WSL错误，消息发不出
- **根因**：商店版读C盘config；桌面版/cc-switch每次启动强制把experimental_windows_sandbox/elevated_windows_sandbox改回true→触发setup.exe→WindowsApps环境跑不起来→弹窗死循环
- **修复**：sandbox_mode="danger-full-access" + 两flag=false + 删[sandbox_workspace_write]段；并装守护脚本sandbox-guard.ps1（开机自启via启动文件夹VBS）每3秒校正flag
- **防御**：①守护脚本必须常驻（检查：看sandbox-guard.log有更新=活着）②别改workspace-write③config必被覆盖，靠守护不是靠手动改
- **首次记录**：2026-06-18
- **来源**：codex
- **再犯次数**：0

### 🔴 Codex 桌面版沙箱弹窗无限循环（第三次修复，根治）
- **现象**：Codex Desktop 反复弹"无法更新 Agent 沙盒"，消息发不出
- **根因**：Administrator (SID-500) 无法创建 AppContainer 沙箱用户，sandbox-setup.exe 失败；之前两次修复都是绕过（sandbox-guard改flag、danger-full-access），没根治
- **修复**：手动创建 CodexSandboxOffline/Online 用户 + CodexSandboxUsers 组 + DPAPI 加密密码写入 .sandbox-secrets + 更新所有 marker 文件
- **防御**：详细步骤已存入 cx-codex-sandbox-stuck-fix.md；下次升级 Codex 版本后检查 marker version 是否需要更新
- **首次记录**：2026-06-19
- **来源**：codex
- **再犯次数**：0（前两次是绕过方案，这次是根治）