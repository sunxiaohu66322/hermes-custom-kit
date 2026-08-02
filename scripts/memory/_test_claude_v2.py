#!/usr/bin/env python3
"""
修复 claude CLI 卡死问题 v2 - 用 -- 分隔参数和 prompt
"""
import json
import subprocess
import time
from pathlib import Path

EMPTY_MCP_PATH = Path("/home/simon/.claude/empty-mcp.json")
LUBAN_BIN = "/usr/local/bin/claude"
PROMPT = "回复OK两个字即可,不要做任何其他事。"


def test(label, cmd, timeout=60):
    print(f"\n[{label}] 测试...")
    print(f"  命令: {' '.join(cmd[:10])} ...")
    start = time.time()
    try:
        r = subprocess.run(
            cmd,
            capture_output=True, text=True, timeout=timeout,
            encoding="utf-8", errors="replace",
            cwd=str(Path.home()), stdin=subprocess.DEVNULL,
        )
        duration = round(time.time() - start, 2)
        print(f"  返回码: {r.returncode}, 耗时: {duration}s")
        print(f"  stdout ({len(r.stdout)}B): {r.stdout[:400]}")
        if r.stderr:
            print(f"  stderr: {r.stderr[:400]}")
        return r.returncode == 0 and bool(r.stdout.strip()), duration
    except subprocess.TimeoutExpired:
        duration = round(time.time() - start, 2)
        print(f"  ❌ {timeout}s 超时")
        return False, duration


# 测试1: --strict-mcp-config + -- 分隔 prompt
ok1, d1 = test("test1: --strict-mcp-config + -- 分隔", [
    LUBAN_BIN, "--print", "--dangerously-skip-permissions",
    "--max-turns", "1", "--output-format", "text",
    "--mcp-config", str(EMPTY_MCP_PATH),
    "--strict-mcp-config",
    "--",  # 分隔选项和位置参数
    PROMPT,
])

# 测试2: --mcp-config 空文件 + -- 分隔(不加 strict)
ok2, d2 = test("test2: --mcp-config 空文件 + -- 分隔", [
    LUBAN_BIN, "--print", "--dangerously-skip-permissions",
    "--max-turns", "1", "--output-format", "text",
    "--mcp-config", str(EMPTY_MCP_PATH),
    "--",
    PROMPT,
])

# 测试3: 把 prompt 通过 -p 选项传入(如果支持)
ok3, d3 = test("test3: 用 --prompt 选项", [
    LUBAN_BIN, "--print", "--dangerously-skip-permissions",
    "--max-turns", "1", "--output-format", "text",
    "--mcp-config", str(EMPTY_MCP_PATH),
    "--strict-mcp-config",
    "--prompt", PROMPT,
])

print("\n" + "=" * 60)
print(f"测试1 (--strict + --): {'✅' if ok1 else '❌'} {d1}s")
print(f"测试2 (空mcp + --):    {'✅' if ok2 else '❌'} {d2}s")
print(f"测试3 (--prompt选项):  {'✅' if ok3 else '❌'} {d3}s")
print("=" * 60)
