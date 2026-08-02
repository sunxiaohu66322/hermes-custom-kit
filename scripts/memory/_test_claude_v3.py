#!/usr/bin/env python3
"""
修复 claude CLI 卡死问题 v3 - 干净的临时禁用 mcp.json 方案
1. 临时移动 mcp.json
2. 调 claude (180s 超时)
3. 恢复 mcp.json
4. 报告结果
"""
import subprocess
import time
import shutil
from pathlib import Path

MCP_PATH = Path("/home/simon/.claude/mcp.json")
MCP_BACKUP = Path("/tmp/mcp.json.v3backup")
LUBAN_BIN = "/usr/local/bin/claude"
PROMPT = "回复OK两个字即可,不要做任何其他事。"


def test_claude_without_mcp():
    """临时禁用 mcp.json,测试 claude"""
    # 1. 备份并移走 mcp.json
    if MCP_PATH.exists():
        shutil.copy2(MCP_PATH, MCP_BACKUP)
        MCP_PATH.unlink()
        print(f"[1] mcp.json 已临时移走 -> {MCP_BACKUP}")
    else:
        print(f"[1] mcp.json 不存在(可能已被移走)")

    try:
        # 2. 调 claude
        cmd = [
            LUBAN_BIN,
            "--print",
            "--dangerously-skip-permissions",
            "--max-turns", "1",
            "--output-format", "text",
            "--",
            PROMPT,
        ]
        print(f"[2] 调用 claude (180s 超时)...")
        print(f"    命令: {' '.join(cmd[:7])} -- '{PROMPT[:20]}...'")
        start = time.time()
        try:
            r = subprocess.run(
                cmd,
                capture_output=True, text=True, timeout=180,
                encoding="utf-8", errors="replace",
                cwd=str(Path.home()), stdin=subprocess.DEVNULL,
            )
            duration = round(time.time() - start, 2)
            print(f"[2] 返回码: {r.returncode}, 耗时: {duration}s")
            print(f"[2] stdout ({len(r.stdout)}B):")
            print("    " + r.stdout[:800].replace("\n", "\n    "))
            if r.stderr:
                print(f"[2] stderr ({len(r.stderr)}B):")
                print("    " + r.stderr[:800].replace("\n", "\n    "))
            return r.returncode, r.stdout, r.stderr, duration
        except subprocess.TimeoutExpired:
            duration = round(time.time() - start, 2)
            print(f"[2] ❌ 180s 超时")
            return -1, "", "timeout", duration
    finally:
        # 3. 恢复 mcp.json (无论如何都要恢复)
        if MCP_BACKUP.exists() and not MCP_PATH.exists():
            shutil.copy2(MCP_BACKUP, MCP_PATH)
            print(f"[3] mcp.json 已恢复")
        elif MCP_PATH.exists():
            print(f"[3] mcp.json 已存在(可能未移走)")
        else:
            print(f"[3] ⚠️ 警告: 无法恢复 mcp.json (备份不存在)")


if __name__ == "__main__":
    print("=" * 60)
    print("claude CLI 修复测试 v3 (临时禁用 mcp.json)")
    print("=" * 60)
    rc, stdout, stderr, duration = test_claude_without_mcp()
    print("\n" + "=" * 60)
    if rc == 0 and stdout.strip():
        print(f"🎉 成功! claude {duration}s 返回正常响应")
        print(f"   响应内容: {stdout.strip()[:200]}")
    elif rc == -1:
        print(f"⚠️ 超时({duration}s),claude 仍卡死")
    else:
        print(f"⚠️ 返回码 {rc},但有响应(可能API错误)")
        print(f"   stderr: {stderr[:300]}")
    print("=" * 60)
