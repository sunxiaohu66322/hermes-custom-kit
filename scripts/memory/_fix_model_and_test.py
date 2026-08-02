#!/usr/bin/env python3
"""
1. 改 settings.json 的 ANTHROPIC_MODEL 为 xopglm52
2. 直连讯飞 API 测 xopglm52 (用 requests 避免 curl 引号陷阱)
3. 通过 xunfei-proxy 测 stream 模式
4. 测 claude CLI 能否秒回
"""
import json
import os
import subprocess
import time
import urllib.request
from pathlib import Path

SETTINGS = Path("/home/simon/.claude/settings.json")
API_KEY = "aec188e7d7c4a880a0ea74950ef09568:MGU4ZTVlMTg4NWZiMmY2MTE3YTU4NTk0"
MODEL = "xopglm52"
ANTHROPIC_URL = "https://maas-coding-api.cn-huabei-1.xf-yun.com/anthropic/v1/messages"


def step1_fix_settings():
    print("[1] 修 settings.json ANTHROPIC_MODEL -> xopglm52")
    if not SETTINGS.exists():
        print("    settings.json 不存在!")
        return False
    # 备份
    bak = SETTINGS.with_suffix(".json.bak.model-fix2")
    if not bak.exists():
        bak.write_text(SETTINGS.read_text(encoding="utf-8"), encoding="utf-8")
    # 改
    d = json.loads(SETTINGS.read_text(encoding="utf-8"))
    old = d.get("env", {}).get("ANTHROPIC_MODEL", "<未设置>")
    d.setdefault("env", {})["ANTHROPIC_MODEL"] = MODEL
    SETTINGS.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"    {old} -> {MODEL}")
    return True


def step2_test_direct_api():
    print("\n[2] 直连讯飞 API 测 xopglm52 (urllib, 避免 curl 陷阱)")
    payload = json.dumps({
        "model": MODEL,
        "max_tokens": 50,
        "messages": [{"role": "user", "content": "回复OK"}],
    }).encode("utf-8")
    req = urllib.request.Request(
        ANTHROPIC_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-api-key": API_KEY,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )
    try:
        start = time.time()
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8")
            dur = round(time.time() - start, 2)
            print(f"    HTTP {resp.status}, {dur}s")
            print(f"    响应: {body[:500]}")
            return resp.status == 200
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        print(f"    HTTP {e.code}: {body[:500]}")
        return False
    except Exception as e:
        print(f"    异常: {e}")
        return False


def step3_test_proxy_nonstream():
    print("\n[3] 通过 xunfei-proxy (101:18721) 测非 stream 模式")
    payload = json.dumps({
        "model": MODEL,
        "max_tokens": 50,
        "stream": False,
        "messages": [{"role": "user", "content": "回复OK"}],
    }).encode("utf-8")
    req = urllib.request.Request(
        "http://192.168.0.101:18721/v1/messages",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-api-key": API_KEY,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )
    try:
        start = time.time()
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8")
            dur = round(time.time() - start, 2)
            print(f"    HTTP {resp.status}, {dur}s")
            print(f"    响应: {body[:500]}")
            return resp.status == 200
    except Exception as e:
        print(f"    异常: {e}")
        return False


def step4_test_proxy_stream():
    print("\n[4] 通过 xunfei-proxy (101:18721) 测 stream 模式")
    payload = json.dumps({
        "model": MODEL,
        "max_tokens": 50,
        "stream": True,
        "messages": [{"role": "user", "content": "回复OK"}],
    }).encode("utf-8")
    req = urllib.request.Request(
        "http://192.168.0.101:18721/v1/messages",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-api-key": API_KEY,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )
    try:
        start = time.time()
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            dur = round(time.time() - start, 2)
            print(f"    HTTP {resp.status}, {dur}s")
            print(f"    响应长度: {len(body)} 字节")
            print(f"    响应前500字符: {body[:500]}")
            return resp.status == 200 and len(body) > 0
    except Exception as e:
        print(f"    异常: {e}")
        return False


def step5_test_claude_cli():
    print("\n[5] 测 claude CLI 能否秒回 (max-turns=1, 30s 超时)")
    cmd = [
        "/usr/local/bin/claude",
        "--print",
        "--dangerously-skip-permissions",
        "--max-turns", "1",
        "--output-format", "text",
        "--",
        "回复OK",
    ]
    start = time.time()
    try:
        r = subprocess.run(
            cmd, capture_output=True, text=True, timeout=30,
            encoding="utf-8", errors="replace",
            cwd=str(Path.home()), stdin=subprocess.DEVNULL,
        )
        dur = round(time.time() - start, 2)
        print(f"    rc={r.returncode}, {dur}s")
        print(f"    stdout: {r.stdout[:300]}")
        if r.stderr:
            print(f"    stderr: {r.stderr[:300]}")
        return r.returncode == 0 and "OK" in r.stdout
    except subprocess.TimeoutExpired:
        dur = round(time.time() - start, 2)
        print(f"    ❌ 30s 超时 ({dur}s)")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("修 model 名 + 测 claude CLI")
    print("=" * 60)
    ok1 = step1_fix_settings()
    if not ok1:
        print("settings.json 修复失败,终止")
        exit(1)
    ok2 = step2_test_direct_api()
    ok3 = step3_test_proxy_nonstream()
    ok4 = step4_test_proxy_stream()
    ok5 = step5_test_claude_cli() if (ok2 and ok3) else False
    print("\n" + "=" * 60)
    print(f"汇总: 直连={ok2} proxy非stream={ok3} proxy stream={ok4} claude CLI={ok5}")
    print("=" * 60)
