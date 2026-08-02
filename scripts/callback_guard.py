#!/usr/bin/env python3
"""callback_guard.py — 监控8088回调服务，挂了就重启，记录状态到哨兵

systemd timer 每60秒跑一次:
  [Unit] Description=Callback Guard (8088)
  [Service] Type=oneshot ExecStart=/usr/bin/python3 /home/simon/.hermes/scripts/callback_guard.py

功能:
  1. GET http://127.0.0.1:8088/api/agent-callback/stats 超时3秒
  2. 失败 → systemctl --user restart codex-dashboard.service
  3. 重启后等5秒再验证
  4. 记录到 /home/simon/.hermes/logs/callback_guard.log
"""
import sys, time, subprocess, urllib.request, urllib.error
from pathlib import Path
from datetime import datetime

URL = "http://127.0.0.1:8088/api/agent-callback/stats"
TIMEOUT = 3
LOG = Path.home() / ".hermes" / "logs" / "callback_guard.log"
LOG.parent.mkdir(parents=True, exist_ok=True)

def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line)

def check() -> bool:
    try:
        req = urllib.request.Request(URL, headers={"User-Agent": "callback_guard"})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status == 200
    except Exception:
        return False

def restart():
    log("8088回调服务无响应，重启 codex-dashboard.service")
    subprocess.run(["systemctl", "--user", "restart", "codex-dashboard.service"],
                   capture_output=True, timeout=15)
    time.sleep(5)
    if check():
        log("重启成功，8088恢复")
    else:
        log("重启后仍无响应，需人工介入")

if __name__ == "__main__":
    if check():
        log("OK 8088正常")
    else:
        restart()
