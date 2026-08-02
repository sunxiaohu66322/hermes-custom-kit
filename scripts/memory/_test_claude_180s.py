#!/usr/bin/env python3
"""
claude CLI 180秒超时测试 + debug 日志
"""
import subprocess
import time
from pathlib import Path

LUBAN_BIN = "/usr/local/bin/claude"
DEBUG_LOG = Path("/tmp/claude_debug2.log")
PROMPT = "回复OK"


def test_claude(timeout):
    print(f"\n调用 claude ({timeout}s 超时, --debug-file)...")
    if DEBUG_LOG.exists():
        DEBUG_LOG.unlink()
    cmd = [
        LUBAN_BIN,
        "--print",
        "--dangerously-skip-permissions",
        "--max-turns", "1",
        "--output-format", "text",
        "--debug-file", str(DEBUG_LOG),
        "--",
        PROMPT,
    ]
    start = time.time()
    try:
        r = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout,
            encoding="utf-8", errors="replace",
            cwd=str(Path.home()), stdin=subprocess.DEVNULL,
        )
        duration = round(time.time() - start, 2)
        print(f"    返回码: {r.returncode}, 耗时: {duration}s")
        print(f"    stdout ({len(r.stdout)}B): {r.stdout[:500]}")
        if r.stderr:
            print(f"    stderr: {r.stderr[:500]}")
        return r.returncode == 0 and bool(r.stdout.strip()), duration
    except subprocess.TimeoutExpired:
        duration = round(time.time() - start, 2)
        print(f"    ❌ {timeout}s 超时")
        return False, duration


def read_debug_tail(lines=40):
    print(f"\n=== debug 日志(最后{lines}行) ===")
    if not DEBUG_LOG.exists():
        print("    日志不存在")
        return
    text = DEBUG_LOG.read_text(encoding="utf-8", errors="replace")
    all_lines = text.split("\n")
    tail = all_lines[-lines:] if len(all_lines) > lines else all_lines
    for line in tail:
        print("    " + line)


if __name__ == "__main__":
    print("=" * 60)
    print("claude CLI 180s 测试 (xunfei-proxy 已修复)")
    print("=" * 60)
    ok, duration = test_claude(180)
    read_debug_tail(50)
    print("\n" + "=" * 60)
    if ok:
        print(f"🎉 成功! {duration}s")
    else:
        print(f"⚠️ 失败 ({duration}s)")
    print("=" * 60)
