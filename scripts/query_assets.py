#!/usr/bin/env python3
"""查询资产管理器已登记服务清单"""
import urllib.request, json
try:
    r = urllib.request.urlopen("http://localhost:8090/api/assets", timeout=3).read()
    d = json.loads(r)
    services = [a for a in d.get("assets", []) if a.get("category") in ("服务", "service", "Service")]
    print(f"Total assets: {len(d.get('assets', []))}, Services: {len(services)}")
    print("--- 已登记服务清单 ---")
    for a in services:
        print(f"{a['id']} | {a['name']} | host={a.get('host','')} | path={a.get('path','')}")
except Exception as e:
    print(f"Error: {e}")
