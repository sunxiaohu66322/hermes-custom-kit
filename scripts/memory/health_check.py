#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""health_check.py — 记忆系统统一健康检查

汇总检查所有子系统状态，输出结构化报告。
可被定时任务调用，也可被agent启动时调用。

检查项:
1. Memos DB 是否存在且可读
2. L0 文件容量是否超限
3. L1 胶囊数量和衰减状态
4. snapshots 目录是否有快照
5. trash/ 和 pending/ 目录状态
6. shared-session-archive.md 最后更新时间
7. 8AI规则同步状态
"""
import sys
import json
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta

try:
    from paths import (HERMES_ROOT, MEMORIES_DIR, SCRIPTS_DIR, MEMOS_DB,
                       SNAPSHOTS_ROOT, TRASH_DIR, PENDING_DIR, ARCHIVE_FILE)
    SNAPSHOTS_DIR = SNAPSHOTS_ROOT
except ImportError:
    HERMES_ROOT = Path(r"/home/simon/.hermes")
    MEMORIES_DIR = HERMES_ROOT / "memories"
    SCRIPTS_DIR = HERMES_ROOT / "scripts" / "memory"
    MEMOS_DB = HERMES_ROOT / "memos.db"
    SNAPSHOTS_DIR = HERMES_ROOT / "snapshots"
    TRASH_DIR = MEMORIES_DIR / "trash"
    PENDING_DIR = MEMORIES_DIR / "pending"
    ARCHIVE_FILE = MEMORIES_DIR / "shared-session-archive.md"

def check_memos():
    """检查Memos DB"""
    if not MEMOS_DB.exists():
        return {"status": "down", "detail": "memos.db not found"}
    try:
        size_mb = MEMOS_DB.stat().st_size / 1024 / 1024
        conn = sqlite3.connect(f"file:{MEMOS_DB}?mode=ro&immutable=1", uri=True, timeout=3)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM traces")
        trace_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM policies")
        policy_count = cursor.fetchone()[0]
        # 最近trace时间
        try:
            cursor.execute("SELECT created_at FROM traces ORDER BY created_at DESC LIMIT 1")
            row = cursor.fetchone()
            last_trace = row[0] if row else "never"
        except Exception:
            last_trace = "unknown"
        conn.close()
        # 判断是否停摆(最近trace超过1天)
        stale = False
        if last_trace and last_trace != "never" and last_trace != "unknown":
            try:
                # Memos时间戳格式可能是Unix epoch或ISO
                if isinstance(last_trace, (int, float)):
                    dt = datetime.fromtimestamp(last_trace)
                else:
                    dt = datetime.fromisoformat(str(last_trace))
                if datetime.now() - dt > timedelta(hours=24):
                    stale = True
            except Exception:
                pass
        return {
            "status": "degraded" if stale else "ok",
            "size_mb": round(size_mb, 1),
            "traces": trace_count,
            "policies": policy_count,
            "last_trace": str(last_trace),
            "stale": stale
        }
    except Exception as e:
        return {"status": "error", "detail": str(e)}

def check_l0():
    """检查L0文件容量"""
    try:
        sys.path.insert(0, str(SCRIPTS_DIR))
        from validate_l0 import get_l0_usage
        usage = get_l0_usage()
        issues = []
        for name, info in usage.items():
            if info["status"] == "overflow":
                issues.append(f"{name} overflow {info['current']}/{info['limit']}")
        return {"status": "ok" if not issues else "overflow", "usage": usage, "issues": issues}
    except Exception as e:
        return {"status": "error", "detail": str(e)}

def check_l1():
    """检查L1胶囊"""
    try:
        sys.path.insert(0, str(SCRIPTS_DIR))
        from decay import scan_capsules, ARCHIVE_THRESHOLD
        capsules = scan_capsules(MEMORIES_DIR)
        total = len(capsules)
        archive_candidates = sum(1 for c in capsules if c[3] < ARCHIVE_THRESHOLD)
        return {
            "status": "ok",
            "total": total,
            "archive_candidates": archive_candidates,
            "threshold": ARCHIVE_THRESHOLD
        }
    except Exception as e:
        return {"status": "error", "detail": str(e)}

def check_snapshots():
    """检查快照"""
    if not SNAPSHOTS_DIR.exists():
        return {"status": "missing", "detail": "snapshots dir not found"}
    snaps = list(SNAPSHOTS_DIR.iterdir())
    snaps = [s for s in snaps if s.is_dir()]
    if not snaps:
        return {"status": "empty", "detail": "no snapshots ever taken"}
    latest = max(snaps, key=lambda s: s.stat().st_mtime)
    latest_dt = datetime.fromtimestamp(latest.stat().st_mtime)
    age_days = (datetime.now() - latest_dt).days
    return {
        "status": "ok",
        "count": len(snaps),
        "latest": latest.name,
        "latest_date": latest_dt.isoformat(),
        "age_days": age_days
    }

def check_dirs():
    """检查辅助目录"""
    trash_ok = TRASH_DIR.exists()
    pending_ok = PENDING_DIR.exists()
    return {
        "status": "ok" if (trash_ok and pending_ok) else "missing",
        "trash": {"exists": trash_ok, "items": len(list(TRASH_DIR.iterdir())) if trash_ok else 0},
        "pending": {"exists": pending_ok, "items": len(list(PENDING_DIR.iterdir())) if pending_ok else 0}
    }

def check_archive():
    """检查会话归档文件"""
    # 尝试两个位置
    for f in [ARCHIVE_FILE, MEMORIES_DIR / "shared-session-archive.md"]:
        if f.exists():
            content = f.read_text(encoding="utf-8", errors="replace")
            lines = content.splitlines()
            # 统计条目(## 开头)
            entries = [l for l in lines if l.startswith("## ") and "|" in l]
            # 最后修改时间
            mtime = datetime.fromtimestamp(f.stat().st_mtime)
            age_days = (datetime.now() - mtime).days
            return {
                "status": "stale" if age_days > 7 else "ok",
                "path": str(f),
                "entries": len(entries),
                "last_modified": mtime.isoformat(),
                "age_days": age_days
            }
    return {"status": "missing", "detail": "shared-session-archive.md not found"}

def check_rule_sync():
    """检查8AI规则同步"""
    try:
        sys.path.insert(0, str(SCRIPTS_DIR))
        from check_rule_sync import check_agent, AGENTS
        synced = 0
        total = len(AGENTS)
        missing = []
        for name, paths in AGENTS:
            ok, _ = check_agent(name, paths)
            if ok:
                synced += 1
            else:
                missing.append(name)
        return {
            "status": "ok" if synced == total else "incomplete",
            "synced": synced,
            "total": total,
            "missing": missing
        }
    except Exception as e:
        return {"status": "error", "detail": str(e)}

def main():
    print("=" * 70)
    print("记忆系统健康检查报告")
    print(f"时间: {datetime.now().isoformat()}")
    print("=" * 70)
    
    checks = {
        "memos": check_memos,
        "l0_capacity": check_l0,
        "l1_capsules": check_l1,
        "snapshots": check_snapshots,
        "dirs": check_dirs,
        "archive": check_archive,
        "rule_sync": check_rule_sync,
    }
    
    results = {}
    overall = "healthy"
    
    for name, func in checks.items():
        try:
            result = func()
            results[name] = result
            status = result.get("status", "unknown")
            icon = {"ok": "✓", "healthy": "✓", "degraded": "⚠", "overflow": "✗", 
                    "down": "✗", "error": "✗", "missing": "?", "empty": "⚠",
                    "stale": "⚠", "incomplete": "⚠"}.get(status, "?")
            print(f"  {icon} {name:15s} {status}")
            if status in ("overflow", "down", "error"):
                overall = "degraded" if overall == "healthy" else overall
            elif status in ("degraded", "stale", "incomplete"):
                if overall == "healthy":
                    overall = "degraded"
        except Exception as e:
            results[name] = {"status": "error", "detail": str(e)}
            print(f"  ✗ {name:15s} error: {e}")
            overall = "degraded"
    
    print("=" * 70)
    print(f"总体状态: {overall}")
    
    # JSON输出给程序读
    if "--json" in sys.argv:
        print(json.dumps({"overall": overall, "checks": results}, ensure_ascii=False, indent=2))
    
    return 0 if overall == "healthy" else 1

if __name__ == "__main__":
    sys.exit(main())
