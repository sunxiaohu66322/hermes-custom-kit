#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""validate_all.py — 批量校验所有记忆胶囊,输出 JSON 给 9123 哨兵消费

用法:
    python validate_all.py [memories_dir]

默认目录: I:\\.hermes\\memories
输出 JSON 到 stdout:
[
  {
    "name": "cx-xxx.md",
    "status": "PASS|FAIL|NON_CAPSULE",
    "capsule_count": 1,
    "errors": [],
    "warnings": []
  }, ...
]
"""
import sys
import json
import subprocess
from pathlib import Path

VALIDATE_SCRIPT = Path(__file__).parent / "validate_capsule.py"
DEFAULT_DIR = Path(r"/home/simon/.hermes\memories")


def validate_one(file_path: Path) -> dict:
    """跑 validate_capsule.py 校验单个文件,返回结果 dict"""
    result = {
        "name": file_path.name,
        "status": "UNKNOWN",
        "capsule_count": 0,
        "errors": [],
        "warnings": [],
    }
    try:
        r = subprocess.run(
            [sys.executable, str(VALIDATE_SCRIPT), str(file_path)],
            capture_output=True, text=True, timeout=10,
            encoding="utf-8", errors="replace"
        )
        out = (r.stdout or "").strip()
        err = (r.stderr or "").strip()
        # 解析输出
        if out.startswith("PASS"):
            result["status"] = "PASS"
        elif out.startswith("FAIL"):
            result["status"] = "FAIL"
        elif "非胶囊文件" in out or out.startswith("OK"):
            result["status"] = "NON_CAPSULE"
        # 解析胶囊数
        if "个胶囊" in out:
            try:
                cnt_str = out.split("个胶囊")[0].split("—")[-1].strip()
                result["capsule_count"] = int(cnt_str)
            except (ValueError, IndexError):
                pass
        # 解析错误(WARN/❌ 行)
        for line in err.splitlines():
            line = line.strip()
            if line.startswith("WARN:"):
                result["warnings"].append(line[5:].strip())
            elif line.startswith("❌"):
                result["errors"].append(line.replace("❌", "").strip())
            elif "❌" in line:
                result["errors"].append(line.replace("❌", "").strip())
    except subprocess.TimeoutExpired:
        result["status"] = "TIMEOUT"
        result["errors"].append("validate_capsule.py 超时(>10s)")
    except Exception as e:
        result["status"] = "ERROR"
        result["errors"].append(f"运行异常: {e}")
    return result


def main():
    target_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DIR
    if not target_dir.exists():
        print(json.dumps({"error": f"目录不存在: {target_dir}"}))
        return 1
    md_files = sorted(target_dir.glob("*.md"))
    results = []
    for f in md_files:
        results.append(validate_one(f))
    # 汇总
    summary = {
        "total": len(results),
        "pass": sum(1 for r in results if r["status"] == "PASS"),
        "fail": sum(1 for r in results if r["status"] == "FAIL"),
        "non_capsule": sum(1 for r in results if r["status"] == "NON_CAPSULE"),
        "error": sum(1 for r in results if r["status"] in ("ERROR", "TIMEOUT", "UNKNOWN")),
    }
    print(json.dumps({"summary": summary, "files": results}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
