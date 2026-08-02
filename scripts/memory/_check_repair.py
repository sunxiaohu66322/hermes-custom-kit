#!/usr/bin/env python3
"""检查鲁班维修结果"""
import json
from pathlib import Path

LOG = Path("/home/simon/.hermes/sentinel-hub-v2/logs/luban_repair.log")
HISTORY = Path("/home/simon/.hermes/sentinel-hub-v2/repair_history.json")

print("=== 鲁班维修日志(最新30行) ===")
if LOG.exists():
    lines = LOG.read_text(encoding="utf-8", errors="replace").splitlines()
    for line in lines[-30:]:
        print(line)
else:
    print("日志文件不存在")

print("\n=== 维修历史最新3条 ===")
if HISTORY.exists():
    d = json.loads(HISTORY.read_text(encoding="utf-8"))
    repairs = d.get("repairs", [])
    print(f"总记录数: {len(repairs)}")
    for r in repairs[-3:]:
        print(f"\n--- {r.get('id','?')} ---")
        print(f"服务: {r.get('service','?')}")
        print(f"状态: {r.get('status','?')}")
        print(f"耗时: {r.get('duration_sec','?')}s")
        print(f"开始: {r.get('started_at','?')}")
        print(f"结束: {r.get('finished_at','?')}")
        print(f"超时: {r.get('timed_out','?')}")
        print(f"根因: {r.get('root_cause','')[:200]}")
        print(f"操作: {r.get('actions','')[:200]}")
        print(f"当前状态: {r.get('current_state','')[:200]}")
        resp = r.get('luban_response','')
        print(f"鲁班回复前500字符: {resp[:500]}")
else:
    print("历史文件不存在")
