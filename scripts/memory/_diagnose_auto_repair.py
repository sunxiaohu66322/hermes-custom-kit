#!/usr/bin/env python3
"""诊断为什么鲁班没自动跑起来维修 Hermes Web UI"""
import json
import requests
import sys
from pathlib import Path

HUB_V2 = "http://127.0.0.1:9123"
HUB_V1 = "http://127.0.0.1:9120"

print("=" * 60)
print("诊断: 为什么鲁班没自动维修 Hermes Web UI")
print("=" * 60)

# 1. 检查 hub_v2 日志
print("\n【1】hub_v2.log 最近的 auto-repair 记录:")
log_path = Path("/home/simon/.hermes/sentinel-hub-v2/logs/hub_v2.log")
if log_path.exists():
    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    repair_lines = [l for l in lines if "auto-repair" in l.lower() or "luban" in l.lower() or "repair" in l.lower()]
    if repair_lines:
        for l in repair_lines[-15:]:
            print(f"  {l}")
    else:
        print("  ✗ 日志里没有任何 auto-repair/luban/repair 记录")
        print(f"  (日志总行数: {len(lines)})")
else:
    print(f"  ✗ 日志文件不存在: {log_path}")

# 2. 检查 /api/alerts
print("\n【2】告警状态 /api/alerts:")
try:
    r = requests.get(f"{HUB_V2}/api/alerts", timeout=5)
    d = r.json()
    print(f"  total={d.get('total')} escalated={d.get('escalated')}")
    print(f"  luban_available={d.get('luban_available')}")
    print(f"  repair_in_progress={d.get('repair_in_progress')}")
    print(f"  repair_failures={d.get('repair_failures')}")
    alerts = d.get("alerts", [])
    if alerts:
        print(f"  最近5条告警:")
        for a in alerts[-5:]:
            print(f"    [{a.get('timestamp')}] {a.get('service')} {a.get('type')} {a.get('message','')[:80]}")
    else:
        print("  ✗ 没有任何告警记录 → 说明 trigger_auto_repair 从没被调用过")
except Exception as e:
    print(f"  ✗ 调用失败: {e}")

# 3. 检查维修历史
print("\n【3】维修历史 /api/repair/history:")
try:
    r = requests.get(f"{HUB_V2}/api/repair/history?limit=5", timeout=5)
    d = r.json()
    print(f"  total={d.get('total')} returned={d.get('returned')}")
    if d.get("total", 0) > 0:
        for rep in d.get("repairs", [])[:3]:
            print(f"    [{rep.get('started_at')}] {rep.get('service')} {rep.get('status')}")
    else:
        print("  ✗ 没有维修历史 → 鲁班从没被调用过")
except Exception as e:
    print(f"  ✗ 调用失败: {e}")

# 4. 检查 9120 旧哨兵返回的 Hermes Web UI 状态
print("\n【4】9120 旧哨兵的 Hermes Web UI 状态:")
try:
    r = requests.get(f"{HUB_V1}/api/status", timeout=5)
    d = r.json()
    monitors = d.get("monitors", [])
    print(f"  9120 返回 {len(monitors)} 个监控点")
    # 找所有 Web UI 相关的
    web_ui_monitors = [m for m in monitors if "web ui" in m.get("name", "").lower() or "web-ui" in m.get("name", "").lower()]
    if not web_ui_monitors:
        # 模糊找
        web_ui_monitors = [m for m in monitors if "hermes" in m.get("name", "").lower() and "web" in m.get("name", "").lower()]
    if not web_ui_monitors:
        # 列出所有 hermes 相关的
        web_ui_monitors = [m for m in monitors if "hermes" in m.get("name", "").lower()]
    print(f"  找到 {len(web_ui_monitors)} 个 Hermes Web UI 相关监控点:")
    for m in web_ui_monitors[:10]:
        print(f"    name={m.get('name')!r}")
        print(f"    status={m.get('status')!r}")
        print(f"    last_error={m.get('last_error','')[:100]!r}")
        print(f"    meaning={m.get('meaning','')[:80]!r}")
        print()
except Exception as e:
    print(f"  ✗ 调用 9120 失败: {e}")

# 5. 直接调 9123 /api/services 看 Hermes Web UI 状态+是否带 auto_repair 字段
print("\n【5】9123 /api/services 里 Hermes Web UI 的状态+auto_repair字段:")
try:
    r = requests.get(f"{HUB_V2}/api/services", timeout=15)
    d = r.json()
    all_svcs = d.get("core_services", []) + d.get("non_core_services", [])
    print(f"  9123 返回 {len(all_svcs)} 个服务")
    web_ui_svcs = [s for s in all_svcs if "web ui" in s.get("name", "").lower() or "web-ui" in s.get("name", "").lower()]
    if not web_ui_svcs:
        web_ui_svcs = [s for s in all_svcs if "hermes" in s.get("name", "").lower() and "web" in s.get("name", "").lower()]
    print(f"  找到 {len(web_ui_svcs)} 个 Hermes Web UI 服务:")
    for s in web_ui_svcs[:5]:
        print(f"    name={s.get('name')!r}")
        print(f"    status={s.get('status')!r}")
        print(f"    tier={s.get('tier')!r}")
        print(f"    has_metadata={s.get('has_metadata')}")
        print(f"    auto_repair={s.get('auto_repair')!r}")
        print(f"    name_cn={s.get('name_cn','')!r}")
        print()
    # 统计所有 error 状态服务
    error_svcs = [s for s in all_svcs if s.get("status") == "error"]
    print(f"  所有 error 状态服务 ({len(error_svcs)} 个):")
    for s in error_svcs:
        print(f"    - {s.get('name')} | auto_repair={s.get('auto_repair','(无)')}")
except Exception as e:
    print(f"  ✗ 调用失败: {e}")

# 6. 检查 hub_v2 模块是否成功导入 luban_repair
print("\n【6】检查 hub_v2 是否成功加载 luban_repair 模块:")
try:
    r = requests.get(f"{HUB_V2}/health", timeout=5)
    d = r.json()
    print(f"  health.luban_available={d.get('luban_available')}")
    if d.get("luban_available"):
        print("  ✓ 模块加载成功")
    else:
        print("  ✗ 模块加载失败! 这就是鲁班没跑的原因")
except Exception as e:
    print(f"  ✗ 调用失败: {e}")

# 7. 检查 systemd 服务启动日志(看模块加载时的 print 输出)
print("\n【7】systemd 启动日志(找'鲁班维修模块加载'):")
import subprocess
r = subprocess.run(["sudo", "journalctl", "-u", "sentinel-hub-v2", "-n", "100", "--no-pager"],
                   capture_output=True, text=True, timeout=10)
out = r.stdout
for line in out.splitlines():
    if "鲁班" in line or "luban" in line.lower() or "模块" in line:
        print(f"  {line}")
if not any("鲁班" in l or "luban" in l.lower() for l in out.splitlines()):
    print("  ✗ 启动日志里没有'鲁班'相关记录")
    # 打印最后10行看启动是否正常
    print("  最后10行启动日志:")
    for l in out.splitlines()[-10:]:
        print(f"  {l}")

print("\n" + "=" * 60)
print("诊断完成")
print("=" * 60)
