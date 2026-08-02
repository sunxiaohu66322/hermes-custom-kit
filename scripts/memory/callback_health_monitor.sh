#!/bin/bash
# callback_health_monitor.sh — 8088回调服务健康监控
# 检查8088是否存活，挂了就重启 codex-dashboard.service
# 由 systemd timer 每 60 秒执行一次

CALLBACK_URL="http://127.0.0.1:8088/api/agent-callback/stats"
LOG_FILE="/home/simon/.hermes/logs/callback-monitor.log"
MAX_LOG_LINES=1000

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" >> "$LOG_FILE"
    # 日志轮转
    if [ $(wc -l < "$LOG_FILE" 2>/dev/null || echo 0) -gt $MAX_LOG_LINES ]; then
        tail -500 "$LOG_FILE" > "${LOG_FILE}.tmp" && mv "${LOG_FILE}.tmp" "$LOG_FILE"
    fi
}

# 探活
RESPONSE=$(curl -s --max-time 5 "$CALLBACK_URL" 2>/dev/null)
if [ $? -ne 0 ] || [ -z "$RESPONSE" ]; then
    log "8088 无响应，重启 codex-dashboard.service"
    systemctl --user restart codex-dashboard.service
    sleep 3
    # 二次验证
    RESPONSE=$(curl -s --max-time 5 "$CALLBACK_URL" 2>/dev/null)
    if [ $? -ne 0 ] || [ -z "$RESPONSE" ]; then
        log "8088 重启后仍无响应，严重故障！"
    else
        log "8088 重启成功，恢复健康"
    fi
else
    # 检查未处理回调数量
    UNPROCESSED=$(echo "$RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin).get('unprocessed',0))" 2>/dev/null || echo "?")
    log "8088 健康，未处理回调: $UNPROCESSED"
fi
