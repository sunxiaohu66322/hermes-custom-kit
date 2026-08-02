#!/usr/bin/env python3
"""
诊断 claude CLI 卡点 - 用 --debug-file 看卡在哪
1. 清理僵尸 claude 进程
2. 临时移走 mcp.json
3. 用 --debug-file 调 claude (60s 超时,够看卡点即可)
4. 恢复 mcp.json
5. 读 debug 日志最后 50 行
"""
import subprocess
import time
import shutil
import os
from pathlib import Path

MCP_PATH = Path("/home/simon/.claude/mcp.json")
MCP_BACKUP = Path("/tmp/mcp.json.diagbackup")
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


def step1_kill_zombies():
    """清理僵尸 claude 进程"""
    print("[1] 清理僵尸 claude 进程...")
    rc, out, _ = run(["pkill", "-f", "claude"], timeout=5)
    time.sleep(1)
    rc, out, _ = run(["pgrep", "-af", "claude"], timeout=5)
    if out.strip():
        print(f"    剩余 claude 进程:\n{out}")
    else:
        print("    已清理干净")


def step2_disable_mcp():
    """临时移走 mcp.json"""
    print("[2] 临时移走 mcp.json...")
    if MCP_PATH.exists():
        shutil.copy2(MCP_PATH, MCP_BACKUP)
        MCP_PATH.unlink()
        print(f"    已移走 -> {MCP_BACKUP}")
    else:
        print("    mcp.json 不存在")


def step3_call_claude_with_debug():
    """用 --debug-file 调 claude"""
    print("[3] 调用 claude (60s 超时, --debug-file)...")
    # 清空旧日志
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
        print(f"    stderr: {r.stderr[:300]}")
        return duration
    except subprocess.TimeoutExpired:
        duration = round(time.time() - start, 2)
        print(f"    ❌ 60s 超时(预期,主要看debug日志)")
        return duration


def step4_read_debug_log():
    """读 debug 日志最后 80 行"""
    print("\n[4] === debug 日志(最后80行) ===")
    if not DEBUG_LOG.exists():
        print("    日志文件不存在")
        return
    try:
        text = DEBUG_LOG.read_text(encoding="utf-8", errors="replace")
        lines = text.split("\n")
        # 显示最后80行
        tail = lines[-80:] if len(lines) > 80 else lines
        for line in tail:
            print("    " + line)
    except Exception as e:
        print(f"    读取失败: {e}")


def step5_restore_mcp():
    """恢复 mcp.json"""
    print("\n[5] 恢复 mcp.json...")
    if MCP_BACKUP.exists() and not MCP_PATH.exists():
        shutil.copy2(MCP_BACKUP, MCP_PATH)
        print("    已恢复")
    elif MCP_PATH.exists():
        print("    mcp.json 已存在")


def step6_test_api_directly():
    """直接 curl 测试 xunfei-proxy 的 messages 端点"""
    print("\n[6] 直接 curl 测试 xunfei-proxy /v1/messages...")
    import json as _json
    payload = _json.dumps({
        "model": "astron-code-latest",
        "max_tokens": 50,
        "messages": [{"role": "user", "content": "回复OK"}]
    })
    cmd = [
        "curl", "-s", "-w", "\\nHTTP %{http_code}, %{time_total}s\\n",
        "-X", "POST", "http://192.168.0.101:18721/v1/messages",
        "-H", "Content-Type: application/json",
        "-H", "x-api-key: aec188e7d7c4a880a0ea74950ef09568:MGU4ZTVlMTg4NWZiMmY2MTE3YTU4NTk0",
        "-H", "anthropic-version: 2023-06-01",
        "-d", payload,
        "--max-time", "30",
    ]
    rc, out, err = run(cmd, timeout=35)
    print(f"    {out[:600]}")


if __name__ == "__main__":
    print("=" * 60)
    print("claude CLI 卡点深度诊断")
    print("=" * 60)
    step1_kill_zombies()
    step2_disable_mcp()
    try:
        step3_call_claude_with_debug()
        step4_read_debug_log()
        step6_test_api_directly()
    finally:
        step5_restore_mcp()
    print("\n" + "=" * 60)
    print("诊断完成")
    print("=" * 60)
