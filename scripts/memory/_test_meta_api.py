#!/usr/bin/env python3
"""测试9123哨兵的新元信息接口"""
import json
import urllib.request

BASE = "http://localhost:9123"

def fetch(path):
    try:
        with urllib.request.urlopen(f"{BASE}{path}", timeout=15) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        return {"error": str(e)}

# 1. /api/metadata 总览
print("=" * 60)
print("1. /api/metadata 总览")
print("=" * 60)
meta = fetch("/api/metadata")
if "error" in meta:
    print(f"❌ {meta['error']}")
else:
    print(f"服务元信息: {meta['service']['total']} 条")
    print(f"  _summary: {meta['service']['_summary']}")
    print(f"项目元信息: {meta['project']['total']} 条")
    print(f"  _summary: {meta['project']['_summary']}")

# 2. /api/metadata/refresh 强制刷新
print()
print("=" * 60)
print("2. /api/metadata/refresh 强制刷新")
print("=" * 60)
refreshed = fetch("/api/metadata/refresh")
print(json.dumps(refreshed, ensure_ascii=False, indent=2))

# 3. /api/services 验证服务有中文名
print()
print("=" * 60)
print("3. /api/services 验证服务有中文名")
print("=" * 60)
svcs = fetch("/api/services")
if "error" in svcs:
    print(f"❌ {svcs['error']}")
else:
    print(f"总服务: {svcs['total']}, OK={svcs['ok']}, Warn={svcs['warn']}, Error={svcs['error']}")
    print(f"核心: {len(svcs['core_services'])}, 非核心: {len(svcs['non_core_services'])}")
    print(f"元信息覆盖: {svcs.get('metadata_count', 0)} 条")
    print()
    print("前5个核心服务示例:")
    for s in svcs["core_services"][:5]:
        print(f"  - {s.get('name','?')} → {s.get('name_cn','无中文名')} | {s.get('purpose','无用途')[:50]} | 保留={s.get('retention','?')}")
    print()
    print("前3个非核心服务示例:")
    for s in svcs["non_core_services"][:3]:
        print(f"  - {s.get('name','?')} → {s.get('name_cn','无中文名')} | {s.get('purpose','无用途')[:50]} | 保留={s.get('retention','?')}")

# 4. /api/projects 验证项目有中文名
print()
print("=" * 60)
print("4. /api/projects 验证项目有中文名")
print("=" * 60)
projs = fetch("/api/projects")
if "error" in projs:
    print(f"❌ {projs['error']}")
else:
    print(f"总项目: {projs['total']}, 活跃={projs['active']}, 维护={projs['maintaining']}, 休眠={projs['dormant']}")
    print(f"元信息覆盖: {projs.get('metadata_count', 0)} 条")
    print(f"核心={projs.get('core_count',0)}, 非核心={projs.get('non_core_count',0)}")
    print(f"保留={projs.get('keep_count',0)}, 待审={projs.get('review_count',0)}, 下线={projs.get('retire_count',0)}")
    print()
    print("前5个项目示例:")
    for p in projs["projects"][:5]:
        print(f"  - {p.get('path','?')}")
        print(f"    中文名: {p.get('name_cn','无')} | 用途: {p.get('purpose','无')[:60]}")
        print(f"    层级: {p.get('tier','?')} | 保留: {p.get('retention','?')} | 元信息: {p.get('has_metadata', False)}")
