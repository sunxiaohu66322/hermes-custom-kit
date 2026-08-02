#!/usr/bin/env python3
"""端到端验证: 查哨兵服务状态 + 触发维修 + 看鲁班有没有跑"""
import json
import time
import urllib.request
from pathlib import Path

HUB = "http://localhost:9123"


def get_services():
    """查所有服务状态"""
    print("[1] 查询 9123 哨兵服务状态...")
    try:
        req = urllib.request.Request(f"{HUB}/api/services", method="GET")
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            services = data.get("services", [])
            print(f"    共 {len(services)} 个服务:")
            for s in services:
                name = s.get("name", "?")
                status = s.get("status", "?")
                mark = "✗" if status in ("error", "down", "failed") else "✓"
                print(f"    {mark} {name}: {status}")
            return services
    except Exception as e:
        print(f"    查询失败: {e}")
        return []


def get_repair_history():
    """查维修历史"""
    print("\n[2] 查询维修历史...")
    try:
        req = urllib.request.Request(f"{HUB}/api/repair/history", method="GET")
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            repairs = data.get("repairs", [])
            print(f"    共 {len(repairs)} 条维修记录")
            for r in repairs[-3:]:  # 最近3条
                rid = r.get("id", "?")
                svc = r.get("service", "?")
                status = r.get("status", "?")
                started = r.get("started_at", "?")
                dur = r.get("duration_sec", "?")
                print(f"    - {rid} | {svc} | {status} | {started} | {dur}s")
            return repairs
    except Exception as e:
        print(f"    查询失败: {e}")
        return []


def trigger_repair_test():
    """手动触发一次鲁班维修测试(用一个虚拟服务名,看鲁班能不能跑)"""
    print("\n[3] 手动触发鲁班维修测试(虚拟服务 'TestRepairProbe')...")
    try:
        payload = json.dumps({
            "service": "TestRepairProbe",
            "error": "这是一次端到端验证测试,鲁班请回复TEST_OK即可,不要真的去修任何东西",
            "log": "test probe for e2e verification",
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{HUB}/api/repair/trigger",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        start = time.time()
        with urllib.request.urlopen(req, timeout=300) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            dur = round(time.time() - start, 2)
            print(f"    HTTP {resp.status}, {dur}s")
            print(f"    维修ID: {data.get('id', '?')}")
            print(f"    状态: {data.get('status', '?')}")
            print(f"    根因: {data.get('root_cause', '?')}")
            print(f"    操作: {data.get('actions', '?')}")
            print(f"    当前状态: {data.get('current_state', '?')}")
            response = data.get("luban_response", "")
            print(f"    鲁班回复前300字符: {response[:300]}")
            return data
    except Exception as e:
        print(f"    触发失败: {e}")
        return None


if __name__ == "__main__":
    print("=" * 60)
    print("端到端验证: 哨兵 -> 鲁班自动维修")
    print("=" * 60)
    services = get_services()
    history_before = get_repair_history()
    count_before = len(history_before)
    print(f"\n    触发前维修记录数: {count_before}")
    result = trigger_repair_test()
    if result:
        print(f"\n[4] 等 60 秒让鲁班跑完...")
        time.sleep(60)
        history_after = get_repair_history()
        count_after = len(history_after)
        print(f"\n    触发后维修记录数: {count_after}")
        if count_after > count_before:
            print("\n[5] 最新维修记录:")
            try:
                req = urllib.request.Request(f"{HUB}/api/repair/history", method="GET")
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    repairs = data.get("repairs", [])
                    if repairs:
                        latest = repairs[-1]
                        print(f"    ID: {latest.get('id')}")
                        print(f"    服务: {latest.get('service')}")
                        print(f"    状态: {latest.get('status')}")
                        print(f"    耗时: {latest.get('duration_sec')}s")
                        print(f"    根因: {latest.get('root_cause','')[:200]}")
                        print(f"    鲁班回复前300字符: {latest.get('luban_response','')[:300]}")
            except Exception as e:
                print(f"    查询失败: {e}")
    print("\n" + "=" * 60)
    print("端到端验证完成 - 看上方最新维修记录的状态")
    print("=" * 60)
