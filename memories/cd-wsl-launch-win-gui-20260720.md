---
decayType: derived
---
# cd-wsl-launch-win-gui-dashboard-hardening

**tr_id**: 待关联  
**写入者**: 墨工(CD)  
**日期**: 2026-07-20

## 场景
WSL2 里用 Python subprocess 调 Windows GUI 程序(WindowsTerminal/pwsh.exe)弹窗口,以及 Codex Dashboard(localhost:8088)稳定性加固.

## 核心经验

### 1. WSL 调 Windows GUI 程序的正确姿势
- **错误**: 用 WSL 路径 `/mnt/c/.../pwsh.exe` 直接传给 WindowsTerminal.exe → WT 不认 WSL 路径,报 0x80070002 系统找不到文件
- **错误**: `subprocess.Popen(shell=True)` 拼 `cmd.exe /c start ... wsl.exe` 长链路 → interop 断裂,窗口弹不出
- **正确**: `cmd.exe /c start "" "C:\Windows 原生路径\WindowsTerminal.exe" --window new -- "C:\原生路径\pwsh.exe" -NoExit -Command "wsl -d Ubuntu -- bash -lc 'codex resume <sid>'"`
  - 所有路径用 **Windows 原生格式**(`C:\...`),不用 WSL `/mnt/` 格式
  - PS7 内层用 **单引号** 包裹 wsl 命令,避免和 cmd 外层双引号嵌套
  - cmd.exe 用 `/c start ""` 让窗口脱离父进程

### 2. Codex Dashboard 稳定性加固
- **根因**: WSL 内存回收/休眠会 SIGKILL(9) 进程,`Restart=on-failure` 不够
- **systemd 加固**: `Restart=always` + `RestartSec=2` + `StartLimitBurst=20` + `KillMode=mixed` + `ExecStartPre=fuser -k 8088/tcp` 清残留端口
- **SSE 长连接堆积**: stream 加 120 秒超时自动断开,客户端重连
- **CDN 本地化**: tailwind(407KB)/alpine(44KB)/highlight.js(122KB) 全下载到 `static/lib/`,FastAPI 挂载 `/static`,index.html 零外部引用
  - 原因: jsdelivr CDN 的 highlight.js 路径 `lib/highlight.min.js` 是 404;Google 字体国内慢;Alpine.js 加载不出来 → 整页交互失效 → 任务列表不渲染

### 3. MCP 配置修复(WSL Codex CLI)
- `uvx` 在 WSL 没装 → pip 装 duckduckgo-mcp-server / minimax-mcp / minimax-coding-plan-mcp,改用 `/home/simon/.local/bin/` 脚本
- `node_repl` 是 Codex Desktop CUA 组件,WSL CLI 用不了,从配置移除
- 项目级 config.toml 的 `model_provider/model_providers/notify` 只允许用户级,项目级会被忽略警告

## 避坑
- `uvicorn.run(limit_max_requests=0)` 某些版本解释为"0 请求就退出" → 服务起不来,删掉该参数
- WT `settings.json` 的 `defaultProfile` GUID `{574e775e-...}` = PowerShell 7
- PowerShell 7 路径: `C:\Program Files\PowerShell\7\pwsh.exe`(不是 System32 下的 powershell.exe,那是 PS5)

## 关键路径
- Dashboard: `/mnt/g/Users/Administrator/Desktop/codex-dashboard/server.py`
- systemd: `~/.config/systemd/user/codex-dashboard.service`
- WT settings: `/mnt/f/Users/Administrator/AppData/Local/Microsoft/Windows Terminal/settings.json`
