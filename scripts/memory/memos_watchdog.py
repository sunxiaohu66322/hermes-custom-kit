#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""memos_watchdog.py — Memos 看门狗（Step 0 基础设施）

每 5 分钟检查 Memos 进程是否存活，不存在则自动重启并告警。
也检查 memos.db 的最后 trace 时间，超过 1 小时无新 trace 则注入 system prompt 告警。

用法:
    python memos_watchdog.py              # 单次检查
    python memos_watchdog.py --daemon     # 守护模式（每5分钟检查一次）
    python memos_watchdog.py --json       # JSON 输出（给 health_check 调）
"""
from __future__ import annotations
import argparse
import json
import os
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

# Memos 配置
MEMOS_DB = Path(r"/home/simon/.hermes\memos.db")
MEMOS_SCRIPT = Path(r"/home/simon/.hermes\scripts\memos_service.py")  # Memos 服务入口
MEMOS_PROCESS_NAME = "memos_service"  # 进程名匹配
HEARTBEAT_THRESHOLD = timedelta(hours=1)  # 超过1小时无新 trace = 告警
POLL_INTERVAL = 300  # 5 分钟


def find_memos_process() -> bool:
    """检查 Memos 进程是否在运行"""
    try:
        # Linux/WSL: ps aux
        result = subprocess.run(
            ["ps", "aux"], capture_output=True, text=True, timeout=10
        )
        return MEMOS_PROCESS_NAME in result.stdout
    except Exception:
        try:
            # Windows: tasklist
            result = subprocess.run(
                ["tasklist"], capture_output=True, text=True, timeout=10
            )
            return MEMOS_PROCESS_NAME in result.stdout.lower()
        except Exception:
            return False  # 查不了就当没在跑


def check_last_trace() -> dict:
    """检查 memos.db 最后一条 trace 的时间"""
    if not MEMOS_DB.exists():
        return {"status": "missing_db", "last_trace": None, "age_hours": None}

    try:
        conn = sqlite3.connect(str(MEMOS_DB))
        cursor = conn.cursor()
        # 尝试查 traces 表
        cursor.execute(
            "SELECT MAX(created_at) FROM traces"
        )
        row = cursor.fetchone()
        conn.close()

        if not row or not row[0]:
            return {"status": "empty", "last_trace": None, "age_hours": None}

        last_ts = row[0]
        # 解析时间戳
        if isinstance(last_ts, str):
            last_dt = datetime.fromisoformat(last_ts.replace("Z", "+00:00"))
        elif isinstance(last_ts, (int, float)):
            last_dt = datetime.fromtimestamp(last_ts)
        else:
            return {"status": "parse_error", "last_trace": str(last_ts), "age_hours": None}

        age = datetime.now(last_dt.tzinfo) - last_dt
        return {
            "status": "stale" if age > HEARTBEAT_THRESHOLD else "ok",
            "last_trace": last_dt.isoformat(),
            "age_hours": round(age.total_seconds() / 3600, 2),
        }
    except Exception as e:
        return {"status": "error", "last_trace": None, "age_hours": None, "error": str(e)}


def restart_memos() -> bool:
    """尝试重启 Memos 服务"""
    if not MEMOS_SCRIPT.exists():
        return False
    try:
        subprocess.Popen(
            [sys.executable, str(MEMOS_SCRIPT)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        time.sleep(3)
        return find_memos_process()
    except Exception:
        return False


def check_once() -> dict:
    """单次检查，返回状态字典"""
    process_alive = find_memos_process()
    trace_info = check_last_trace()

    result = {
        "timestamp": datetime.now().isoformat(),
        "process_alive": process_alive,
        "trace": trace_info,
        "overall": "ok",
    }

    # 判定整体状态
    if not process_alive:
        result["overall"] = "down"
        # 尝试重启
        if restart_memos():
            result["overall"] = "restarted"
            result["action"] = "auto-restarted"
        else:
            result["action"] = "restart_failed"
    elif trace_info.get("status") == "stale":
        result["overall"] = "stale"
        result["action"] = "inject_warning"
    elif trace_info.get("status") in ("missing_db", "empty", "error"):
        result["overall"] = "degraded"

    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Memos 看门狗")
    parser.add_argument("--daemon", action="store_true", help="守护模式")
    parser.add_argument("--json", action="store_true", help="JSON 输出")
    args = parser.parse_args()

    if args.daemon:
        while True:
            result = check_once()
            if result["overall"] != "ok":
                print(
                    f"[{datetime.now().isoformat()}] "
                    f"Memos: {result['overall']}, action={result.get('action', 'none')}",
                    file=sys.stderr,
                )
            time.sleep(POLL_INTERVAL)
        return 0

    result = check_once()
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        status_icon = {"ok": "✓", "down": "✗", "stale": "⚠", "degraded": "?", "restarted": "↻"}.get(
            result["overall"], "?"
        )
        print(f"[{status_icon}] Memos: {result['overall']}")
        print(f"  进程: {'存活' if result['process_alive'] else '不存在'}")
        t = result["trace"]
        if t.get("last_trace"):
            print(f"  最后 trace: {t['last_trace']} ({t.get('age_hours', '?')}h ago)")
        else:
            print(f"  最后 trace: {t.get('status', 'unknown')}")
        if result.get("action"):
            print(f"  动作: {result['action']}")

    return 0 if result["overall"] in ("ok", "restarted") else 1


if __name__ == "__main__":
    sys.exit(main())
