#!/bin/bash
# J盘 AI 工作盘 - 自动切换到工作区
cd /mnt/j/SimonApp/AI-Workspace 2>/dev/null || cd /mnt/j
exec ~/.npm-global/bin/claude agents --dangerously-skip-permissions
