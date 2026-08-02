#!/usr/bin/env python3
"""
诊断 claude CLI 卡点 v2 - 不 pkill,直接诊断
"""
import subprocess
import time
import shutil
import json
from pathlib import Path

MCP_PATH = Path("/home/simon/.claude/mcp.json")
MCP_BACKUP = Path("/tmp/mcp.json.diag2")
LUBAN_BIN = "/usr/local/bin/claude"
DEBUG_LOG = Path("/tmp/claude_debug.log")
PROMPT = "回复OK"


def run(cmd, timeout=30):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                          encoding="utf-8", errors="replace")
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"


# 1. 查僵尸 claude 进程(只查不杀)
print("[1] 查 claude 进程...")
rc, out, _ = run(["pgrep", "-af", "/usr/local/bin/claude"], timeout=5)
print(f"    claude 进程: {out.strip() or '无'}")

# 2. 临时移走 mcp.json
print("\n[2] 临时移走 mcp.json...")
if MCP_PATH.exists():
    shutil.copy2(MCP_PATH, MCP_BACKUP)
    MCP_PATH.unlink()
    print(f"    已移走")
else:
    print("    mcp.json 不存在")

try:
    # 3. 用 --debug-file 调 claude (60s 超时)
    print("\n[3] 调用 claude (60s, --debug-file)...")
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
            cmd, capture_output=True, text=True, timeout=60,
            encoding="utf-8", errors="replace",
            cwd=str(Path.home()), stdin=subprocess.DEVNULL,
        )
        duration = round(time.time() - start, 2)
        print(f"    返回码: {r.returncode}, 耗时: {duration}s")
        print(f"    stdout: {r.stdout[:300]}")
        if r.stderr:
            print(f"    stderr: {r.stderr[:300]}")
    except subprocess.TimeoutExpired:
        duration = round(time.time() - start, 2)
        print(f"    ❌ 60s 超时(预期,看debug日志)")

    # 4. 读 debug 日志
    print("\n[4] === debug 日志(最后60行) ===")
    if DEBUG_LOG.exists():
        text = DEBUG_LOG.read_text(encoding="utf-8", errors="replace")
        lines = text.split("\n")
        tail = lines[-60:] if len(lines) > 60 else lines
        for line in tail:
            print("    " + line)
    else:
        print("    日志文件不存在")

    # 5. 直接 curl 测试 xunfei-proxy 的 messages 端点
    print("\n[5] 直接 curl 测试 xunfei-proxy /v1/messages...")
    payload = json.dumps({
        "model": "astron-code-latest",
        "max_tokens": 50,
        "messages": [{"role": "user", "content": "回复OK"}]
    })
    cmd = [
        "curl", "-s", "-w", "\nHTTP %{http_code}, %{time_total}s\n",
        "-X", "POST", "http://192.168.0.101:18721/v1/messages",
        "-H", "Content-Type: application/json",
        "-H", "x-api-key: aec188e7d7c4a880a0ea74950ef09568:MGU4ZTVlMTg4NWZiMmY2MTE3YTU4NTk0",
        "-H", "anthropic-version: 2023-06-01",
        "-d", payload,
        "--max-time", "30",
    ]
    rc, out, err = run(cmd, timeout=35)
    print(f"    {out[:600]}")

finally:
    # 恢复 mcp.json
    print("\n[6] 恢复 mcp.json...")
    if MCP_BACKUP.exists() and not MCP_PATH.exists():
        shutil.copy2(MCP_BACKUP, MCP_PATH)
        print("    已恢复")
    elif MCP_PATH.exists():
        print("    mcp.json 已存在")

print("\n" + "=" * 60)
print("诊断完成")
