#!/usr/bin/env python3
"""
WebUI Session Monitor — 监控session mqcbgmk35w9lb4的连接状态
每30秒检查一次：Gateway健康、Bridge状态、Session活跃度
"""

import urllib.request
import json
import sqlite3
import time
import socket
import sys
import os
from datetime import datetime

SESSION_ID = "mqcbgmk35w9lb4"
DB_PATH = r"I:\.hermes\webui\hermes-web-ui.db"
GATEWAY_URL = "http://127.0.0.1:8642/health"
BRIDGE_HOST = "127.0.0.1"
BRIDGE_PORT = 18765
CHECK_INTERVAL = 30  # seconds

def check_gateway():
    try:
        req = urllib.request.Request(GATEWAY_URL)
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read())
            return data.get("status") == "ok"
    except:
        return False

def check_bridge():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(3)
        s.connect((BRIDGE_HOST, BRIDGE_PORT))
        s.close()
        return True
    except:
        return False

def check_session():
    try:
        db = sqlite3.connect(DB_PATH)
        cur = db.cursor()
        cur.execute("SELECT message_count, last_active, title FROM sessions WHERE id = ?", (SESSION_ID,))
        row = cur.fetchone()
        db.close()
        if row:
            mc, la, title = row
            age = int(time.time()) - la
            return {"messages": mc, "last_active_age": age, "title": title}
        return None
    except Exception as e:
        return {"error": str(e)}

def log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)

def main():
    log(f"=== 监控启动: session={SESSION_ID} ===")
    log(f"检查间隔: {CHECK_INTERVAL}s")
    
    prev_msgs = 0
    alert_count = 0
    
    while True:
        gw = check_gateway()
        br = check_bridge()
        sess = check_session()
        
        gw_status = "OK" if gw else "DOWN"
        br_status = "OK" if br else "STUCK"
        
        if sess and "error" not in sess:
            msgs = sess["messages"]
            age = sess["last_active_age"]
            new_msgs = msgs - prev_msgs if prev_msgs > 0 else 0
            prev_msgs = msgs
            
            if new_msgs > 0:
                log(f"✅ 活跃 | GW={gw_status} Bridge={br_status} | +{new_msgs}条新消息 (共{msgs}) | 最后活动{age}s前")
                alert_count = 0
            elif age < 120:
                log(f"🟢 正常 | GW={gw_status} Bridge={br_status} | 共{msgs}条 | 最后活动{age}s前")
                alert_count = 0
            else:
                alert_count += 1
                log(f"⚠️ 不活跃 | GW={gw_status} Bridge={br_status} | 共{msgs}条 | 最后活动{age}s前 | 连续{alert_count}次")
                
                if alert_count >= 3 and not gw:
                    log(f"🔴 ALERT: Gateway连续{alert_count}次DOWN！可能又被杀了")
                    
        elif sess and "error" in sess:
            log(f"❌ DB错误: {sess['error']}")
        else:
            log(f"❌ Session不存在 | GW={gw_status} Bridge={br_status}")
        
        time.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    main()
