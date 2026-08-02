#!/usr/bin/env bash
# Codex CLI (WSL) turn-ended notify hook
# 触发时机: Codex 会话结束时 (Ctrl+C 或自然结束)
# 作用: 先跑归档，再结束
set -euo pipefail
export PATH="/home/simon/.local/bin:$HOME/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
SCRIPT_DIR="/mnt/i/.hermes/scripts/memory"
python3 "$SCRIPT_DIR/pre_exit_archive.py" --agent "Codex CLI (WSL)" "$@"
