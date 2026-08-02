#!/bin/bash
# Gateway稳定性监控脚本
LOG="/i/.hermes/logs/gateway-monitor.log"
INTERVAL=30  # 每30秒检查一次
LAST_PID=""

while true; do
    TS=$(date '+%Y-%m-%d %H:%M:%S')
    
    # 检查gateway健康
    HEALTH=$(curl -s --connect-timeout 3 http://127.0.0.1:8642/health 2>&1)
    if echo "$HEALTH" | grep -q "ok"; then
        GW_STATUS="OK"
    else
        GW_STATUS="DOWN"
    fi
    
    # 检查gateway PID
    GW_PID=$(wmic process where "CommandLine like '%gateway run%'" get ProcessId 2>&1 | grep -o '[0-9]*' | head -1)
    
    # 检查PID是否变化
    if [ -n "$LAST_PID" ] && [ "$LAST_PID" != "$GW_PID" ]; then
        echo "[$TS] PID_CHANGED: $LAST_PID -> $GW_PID" >> "$LOG"
    fi
    LAST_PID="$GW_PID"
    
    # 检查session活跃度
    SESSION_INFO=$(python3 -c "
import sqlite3
from datetime import datetime
db = sqlite3.connect('I:/.hermes/webui/hermes-web-ui.db')
cursor = db.cursor()
cursor.execute('SELECT last_active FROM sessions WHERE id LIKE \"%mq5eb89%\"')
row = cursor.fetchone()
if row and row[0]:
    dt = datetime.fromtimestamp(row[0])
    diff = (datetime.now() - dt).total_seconds() / 60
    print(f'{diff:.1f}')
else:
    print('N/A')
" 2>&1)
    
    # 记录日志
    echo "[$TS] GW=$GW_STATUS PID=$GW_PID mq5eb89_last=${SESSION_INFO}m" >> "$LOG"
    
    # 如果gateway DOWN，尝试重启
    if [ "$GW_STATUS" = "DOWN" ]; then
        echo "[$TS] GATEWAY DOWN - attempting restart" >> "$LOG"
        schtasks //run //tn "Hermes_Gateway" >> "$LOG" 2>&1
        sleep 10
        
        # 验证重启
        HEALTH2=$(curl -s --connect-timeout 3 http://127.0.0.1:8642/health 2>&1)
        if echo "$HEALTH2" | grep -q "ok"; then
            echo "[$TS] RESTART SUCCESS" >> "$LOG"
        else
            echo "[$TS] RESTART FAILED" >> "$LOG"
        fi
    fi
    
    sleep $INTERVAL
done
