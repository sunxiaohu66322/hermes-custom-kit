#!/bin/bash
# launch-codex-agents.sh - 启动 Codex CLI (WSL)
# J盘 AI 工作盘 - 自动切换到工作区

ADAPTER_PORT=15723

# 检查adapter端口
if ! ss -tln 2>/dev/null | grep -q ":${ADAPTER_PORT}"; then
    echo "================================================" >&2
    echo "  Codex adapter (端口 ${ADAPTER_PORT}) 未监听!" >&2
    echo "  Codex 连不上讯飞一号,会启动后立即退出。" >&2
    echo "" >&2
    echo "  请先双击桌面 WSL-Codex-Restart.bat 启动 adapter," >&2
    echo "  然后再点本快捷方式开 Codex 窗口。" >&2
    echo "================================================" >&2
    echo ""
    echo "5秒后仍尝试启动 codex (可能失败)..."
    sleep 5
fi

# J盘 AI 工作盘
cd /mnt/j/SimonApp/AI-Workspace 2>/dev/null || cd /mnt/j

# 启动 codex (TUI交互模式) — 全权放行,不再弹审批框
exec ~/.npm-global/bin/codex --dangerously-bypass-approvals-and-sandbox
