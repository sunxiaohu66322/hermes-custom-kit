#!/usr/bin/env python3
"""Keepalive for Agent Channel dashboard (port 9216).
1. Auto-update portproxy with current WSL IP
2. Check if dashboard is running; if not, restart it."""
import subprocess, time, os, sys, urllib.request, json

DASHBOARD = "/mnt/j/SimonApp/AI-Workspace/active/20260801_agent_channel/dashboard.py"
PORT = 9216
LOG = "/tmp/keepalive-agent-channel.log"
PS = "/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"

def is_running():
    try:
        r = urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/status", timeout=3)
        return r.status == 200
    except:
        return False

def get_wsl_ip():
    try:
        return subprocess.check_output(["hostname", "-I"], text=True).strip().split()[0]
    except:
        return None

def update_portproxy(ip):
    """Delete old rule and add new one with current WSL IP."""
    try:
        subprocess.run([PS, "-NoProfile", "-Command",
            f"Start-Process netsh -ArgumentList 'interface portproxy delete v4tov4 listenport={PORT} listenaddress=0.0.0.0' -Verb RunAs -WindowStyle Hidden"],
            capture_output=True, timeout=10)
        time.sleep(1)
        subprocess.run([PS, "-NoProfile", "-Command",
            f"Start-Process netsh -ArgumentList 'interface portproxy add v4tov4 listenport={PORT} listenaddress=0.0.0.0 connectport={PORT} connectaddress={ip}' -Verb RunAs -WindowStyle Hidden"],
            capture_output=True, timeout=10)
        time.sleep(1)
    except Exception as e:
        with open(LOG, "a") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] portproxy update FAILED: {e}\n")

def restart():
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    subprocess.run(["pkill", "-f", "dashboard.py"], capture_output=True)
    time.sleep(1)
    proc = subprocess.Popen(
        ["python3", DASHBOARD],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True
    )
    with open(LOG, "a") as f:
        f.write(f"[{ts}] restarted dashboard (pid={proc.pid})\n")
    return proc.pid

if __name__ == "__main__":
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    # 1. Always update portproxy (in case WSL IP changed)
    wsl_ip = get_wsl_ip()
    if wsl_ip:
        update_portproxy(wsl_ip)
    # 2. Check dashboard
    if is_running():
        with open(LOG, "a") as f:
            f.write(f"[{ts}] OK (ip={wsl_ip})\n")
    else:
        with open(LOG, "a") as f:
            f.write(f"[{ts}] DOWN, restarting (ip={wsl_ip})...\n")
        restart()
        time.sleep(3)
        if is_running():
            with open(LOG, "a") as f:
                f.write(f"[{ts}] OK (after restart)\n")
        else:
            with open(LOG, "a") as f:
                f.write(f"[{ts}] STILL DOWN after restart\n")
