---
name: WSL能力全面释放-解除13项限制
description: 解除WSL里Codex CLI和Claude Code的全部性能/权限限制，内核层+配置层+虚拟机层
created: 2026-07-22
tags: [WSL, Codex, Claude-Code, 性能优化, 沙箱, 权限]
decayType: derived
---

# WSL 能力全面释放（2026-07-22）

## 背景

用户要求解除 WSL 里 Code Agent（Codex CLI + Claude Code）的所有能力限制，除了防乱删文件的沙箱外，其他全部开放。

## 解除的 13 项限制

### 内核层（sysctl/ulimit，即时生效）
1. `kernel.yama.ptrace_scope` 1→0（允许调试器附加任意进程）
2. `ulimit -c` 0→unlimited（允许 core dump）
3. `fs.inotify.max_user_watches` 524288→1048576（翻倍）
4. Docker iptables FORWARD DROP→ACCEPT
5. AppArmor 确认未运行

### 配置层（Codex + Claude Code）
6. Codex `js_repl` false→true
7. Codex `shell_environment_policy.inherit = "all"`（继承全部环境变量）
8. Claude Code 删除 `block-webfetch.sh` 钩子（WebFetch 不再被物理拦截）
9. Claude Code 删除 `deepseek-adversary-reminder.py` 钩子（改代码不再注入审查提醒）
10. Claude Code 移除 `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`
11. Claude Code `API_TIMEOUT_MS` 600000→900000，`MAX_RETRIES` 300→500
12. Claude Code filesystem MCP 路径从1个扩展到8个（C/D/F/G/I盘+home+tmp+workspace）

### WSL 虚拟机层（.wslconfig，需 wsl --shutdown 重启生效）
13. memory 8GB→16GB, swap 4GB→8GB, firewall true→false

## 关键发现

- 上一轮对话（019f85c9）已修复核心问题：`sandbox_policy`→`sandbox_mode`（错误键名被静默忽略，沙箱从未关过）
- `block-webfetch.sh` 钩子完全阻断 WebFetch 工具，迫使降级到 curl
- `deepseek-adversary-reminder.py` 每次改代码都注入提醒，拖慢速度
- Docker 默认 FORWARD DROP 策略会阻断容器网络转发
- `.wslconfig` firewall=true 让 Windows 防火墙过滤 WSL 流量

## 遗留
- `.wslconfig` 改动需 `wsl --shutdown` 重启生效
- duckduckgo MCP 仍 pending approval（非核心）
