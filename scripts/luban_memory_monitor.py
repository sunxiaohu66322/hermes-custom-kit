#!/usr/bin/env python3
"""Luban Memory Monitor - 监测1号Linux节点内存，超阈值回退3号

部署位置: I:\hermes\luban_memory_monitor.py (3号Windows)
运行方式: Hermes cron 定时触发 (每5分钟)
功能:
  1. SSH到1号(192.168.0.101)取内存数据
  2. 计算内存使用率
  3. 超过阈值时写告警文件 + 输出告警信息
  4. Hermes cron根据输出决定是否通知主人

告警文件: C:/Users/Administrator/.hermes/luban/memory_status.json
  - 其他组件(守卫/路由)可读取此文件决定是否往1号分任务
"""

import json
import os
import subprocess
import sys
from datetime import datetime

# === Config ===
LUBAN_HOST = "simon@192.168.0.101"
SSH_TIMEOUT = 5
WARN_THRESHOLD = 75   # percent - 黄色告警
CRIT_THRESHOLD = 85   # percent - 红色告警，停止往1号分任务
SWAP_WARN_THRESHOLD = 50  # swap使用率告警

# Status file - 其他组件读取此文件判断1号是否可承接任务
STATUS_DIR = os.path.join(os.environ.get('USERPROFILE', os.path.expanduser('~')),
                          '.hermes', 'luban')
STATUS_FILE = os.path.join(STATUS_DIR, 'memory_status.json')


def ssh_exec(cmd: str) -> str:
    """Execute command on 1号 via SSH."""
    result = subprocess.run(
        ['ssh', '-o', f'ConnectTimeout={SSH_TIMEOUT}', '-o', 'BatchMode=yes',
         LUBAN_HOST, cmd],
        capture_output=True, text=True, timeout=SSH_TIMEOUT + 5
    )
    if result.returncode != 0:
        raise RuntimeError(f"SSH failed (rc={result.returncode}): {result.stderr.strip()}")
    return result.stdout.strip()


def get_memory_info() -> dict:
    """Get memory info from 1号 Linux node."""
    # Parse `free -b` output (bytes)
    output = ssh_exec("free -b")
    lines = output.strip().split('\n')
    if len(lines) < 2:
        raise RuntimeError("Unexpected free output")

    parts = lines[1].split()
    if parts[0] != 'Mem:':
        raise RuntimeError(f"Unexpected Mem line: {lines[1]}")

    total = int(parts[1])
    used = int(parts[2])
    available = int(parts[6])

    # Swap
    swap_parts = lines[2].split() if len(lines) > 2 else []
    swap_total = int(swap_parts[1]) if len(swap_parts) > 1 else 0
    swap_used = int(swap_parts[2]) if len(swap_parts) > 2 else 0

    # Also get top memory consumers
    try:
        top_output = ssh_exec("ps aux --sort=-%mem | head -8")
    except Exception:
        top_output = ""

    # Uptime
    try:
        uptime = ssh_exec("uptime -p 2>/dev/null || uptime")
    except Exception:
        uptime = "unknown"

    # Calculate
    used_pct = (total - available) / total * 100 if total > 0 else 0
    swap_pct = swap_used / swap_total * 100 if swap_total > 0 else 0

    return {
        'total_gb': round(total / 1024**3, 1),
        'used_gb': round(used / 1024**3, 1),
        'available_gb': round(available / 1024**3, 1),
        'used_pct': round(used_pct, 1),
        'swap_total_gb': round(swap_total / 1024**3, 1),
        'swap_used_gb': round(swap_used / 1024**3, 1),
        'swap_pct': round(swap_pct, 1),
        'top_consumers': top_output,
        'uptime': uptime,
    }


def determine_status(mem: dict) -> tuple:
    """Determine node status based on memory.
    Returns (status, can_accept_tasks, message)
    """
    pct = mem['used_pct']
    swap_pct = mem['swap_pct']

    if pct >= CRIT_THRESHOLD or swap_pct >= 80:
        return ('critical', False,
                f"1号内存严重不足! RAM {pct}%/Swap {swap_pct}% — 停止往1号分任务，回退3号")
    elif pct >= WARN_THRESHOLD or swap_pct >= SWAP_WARN_THRESHOLD:
        return ('warning', True,  # still accept but with caution
                f"1号内存偏紧: RAM {pct}%/Swap {swap_pct}% — 可接轻量任务，大任务回退3号")
    else:
        return ('ok', True,
                f"1号内存正常: RAM {pct}%/Swap {swap_pct}% — 可正常承接任务")


def write_status(mem: dict, status: str, can_accept: bool):
    """Write status file for other components to read."""
    os.makedirs(STATUS_DIR, exist_ok=True)
    data = {
        'timestamp': datetime.now().isoformat(),
        'node': '1号-Linux',
        'host': '192.168.0.101',
        'status': status,
        'can_accept_tasks': can_accept,
        'memory': {
            'total_gb': mem['total_gb'],
            'used_gb': mem['used_gb'],
            'available_gb': mem['available_gb'],
            'used_pct': mem['used_pct'],
            'swap_pct': mem['swap_pct'],
        },
    }
    with open(STATUS_FILE, 'w') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return data


def main():
    try:
        mem = get_memory_info()
    except Exception as e:
        # SSH失败 — 1号可能宕机，标记不可用
        os.makedirs(STATUS_DIR, exist_ok=True)
        data = {
            'timestamp': datetime.now().isoformat(),
            'node': '1号-Linux',
            'host': '192.168.0.101',
            'status': 'unreachable',
            'can_accept_tasks': False,
            'error': str(e),
        }
        with open(STATUS_FILE, 'w') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"1号不可达: {e}")
        return 1

    status, can_accept, msg = determine_status(mem)
    data = write_status(mem, status, can_accept)

    # Output for Hermes cron (non-empty = notification, empty = silent)
    # no_agent=True cron: empty stdout means silent, no notification sent
    # Only print when status is not 'ok' to avoid spamming
    if status != 'ok':
        print(msg)
        print(f"   RAM: {mem['used_gb']:.1f}/{mem['total_gb']:.1f}GB  "
              f"Available: {mem['available_gb']:.1f}GB  "
              f"Swap: {mem['swap_used_gb']:.1f}/{mem['swap_total_gb']:.1f}GB ({mem['swap_pct']:.0f}%)")
        print(f"   Uptime: {mem['uptime']}")

    if status == 'critical':
        print(f"\n   建议: 大任务回退3号，只保留鲁班核心+轻量cron")
        if mem['top_consumers']:
            print(f"\n   Top memory consumers:")
            for line in mem['top_consumers'].split('\n')[:6]:
                print(f"   {line}")

    return 0 if status != 'critical' else 2


if __name__ == '__main__':
    sys.exit(main())
