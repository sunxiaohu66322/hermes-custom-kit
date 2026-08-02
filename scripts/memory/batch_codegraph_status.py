#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""batch_codegraph_status.py — 批量查询多个项目的 CodeGraph 索引状态(快速版)

优化说明(2026-07-01):
  旧版逐个调 `codegraph status --json` 命令,82个项目×8秒=11分钟,会超时。
  新版直接检查 .codegraph/codegraph.db 文件是否存在,1秒内完成82个项目。

用法:
    python batch_codegraph_status.py [inventory_json_path]

默认读取: I:\\.hermes\\scripts\\memory\\project_inventory.json
输出 JSON 到 stdout
"""
import sys
import json
from pathlib import Path
from datetime import datetime

DEFAULT_INVENTORY = Path(r"/home/simon/.hermes\scripts\memory\project_inventory.json")


def check_one(project_path: str) -> dict:
    """检查单个项目的 CodeGraph 状态(文件系统检查,不调命令,极快)"""
    result = {
        "path": project_path,
        "initialized": False,
        "lastIndexed": None,
        "db_size_mb": 0,
        "error": None,
    }
    try:
        p = Path(project_path)
        if not p.exists():
            result["error"] = "path not exist"
            return result
        db = p / ".codegraph" / "codegraph.db"
        if db.exists():
            stat = db.stat()
            result["initialized"] = True
            result["db_size_mb"] = round(stat.st_size / (1024 * 1024), 2)
            result["lastIndexed"] = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
        else:
            result["error"] = "no .codegraph/db"
    except Exception as e:
        result["error"] = str(e)[:200]
    return result


def main():
    inv_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_INVENTORY
    if not inv_path.exists():
        print(json.dumps({"error": f"inventory not found: {inv_path}"}))
        return 1
    try:
        # BOM 自动检测
        with open(inv_path, "rb") as fb:
            raw = fb.read()
        if raw.startswith(b"\xef\xbb\xbf"):
            text = raw[3:].decode("utf-8", errors="replace")
        elif raw.startswith(b"\xff\xfe"):
            text = raw[2:].decode("utf-16-le", errors="replace")
        elif raw.startswith(b"\xfe\xff"):
            text = raw[2:].decode("utf-16-be", errors="replace")
        else:
            text = raw.decode("utf-8", errors="replace")
        inv = json.loads(text)
    except Exception as e:
        print(json.dumps({"error": f"read inv fail: {e}"}))
        return 1
    projects = inv.get("projects", []) if isinstance(inv, dict) else inv
    results = []
    indexed_count = 0
    for p in projects:
        path = p.get("path", "") if isinstance(p, dict) else ""
        if not path:
            continue
        r = check_one(path)
        if r["initialized"]:
            indexed_count += 1
        results.append(r)
    output = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total": len(results),
        "indexed": indexed_count,
        "not_indexed": len(results) - indexed_count,
        "results": results,
    }
    print(json.dumps(output, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
