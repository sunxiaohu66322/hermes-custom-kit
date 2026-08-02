#!/usr/bin/env python3
"""
修复 claude CLI 卡死问题(101节点)
1. 备份 settings.json
2. 修复 env.ANTHROPIC_BASE_URL: 103:18721 -> 101:18721
3. 创建空 MCP 配置文件 /home/simon/.claude/empty-mcp.json
4. 用 --mcp-config + --strict-mcp-config 测试 claude 秒回
"""
import json
import subprocess
import time
import shutil
from pathlib import Path

SETTINGS_PATH = Path("/home/simon/.claude/settings.json")
BACKUP_PATH = Path("/home/simon/.claude/settings.json.bak.fix-claude-cli")
EMPTY_MCP_PATH = Path("/home/simon/.claude/empty-mcp.json")
LUBAN_BIN = "/usr/local/bin/claude"


def step1_backup():
    """备份 settings.json"""
    if BACKUP_PATH.exists():
        print(f"[1] 备份已存在: {BACKUP_PATH}")
        return
    shutil.copy2(SETTINGS_PATH, BACKUP_PATH)
    print(f"[1] 已备份: {SETTINGS_PATH} -> {BACKUP_PATH}")


def step2_fix_base_url():
    """修复 env.ANTHROPIC_BASE_URL"""
    data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    old_url = data.get("env", {}).get("ANTHROPIC_BASE_URL", "")
    new_url = "http://192.168.0.101:18721"
    if old_url == new_url:
        print(f"[2] env.ANTHROPIC_BASE_URL 已正确: {old_url}")
        return
    data["env"]["ANTHROPIC_BASE_URL"] = new_url
    SETTINGS_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[2] 已修复 env.ANTHROPIC_BASE_URL: {old_url} -> {new_url}")


def step3_create_empty_mcp():
    """创建空 MCP 配置文件(用于 --mcp-config + --strict-mcp-config)"""
    EMPTY_MCP_PATH.write_text(json.dumps({"mcpServers": {}}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[3] 已创建空 MCP 配置: {EMPTY_MCP_PATH}")


def step4_test_claude():
    """用新参数测试 claude 秒回"""
    prompt = "回复OK两个字即可,不要做任何其他事。"
    cmd = [
        LUBAN_BIN,
        "--print",
        "--dangerously-skip-permissions",
        "--max-turns", "1",
        "--output-format", "text",
        "--mcp-config", str(EMPTY_MCP_PATH),
        "--strict-mcp-config",
        prompt,
    ]
    print(f"[4] 测试 claude (超时60s, --strict-mcp-config)...")
    print(f"    命令: {' '.join(cmd[:8])} ... {prompt[:30]}")
    start = time.time()
    try:
        r = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60,
            encoding="utf-8",
            errors="replace",
            cwd=str(Path.home()),
            stdin=subprocess.DEVNULL,
        )
        duration = round(time.time() - start, 2)
        print(f"[4] 返回码: {r.returncode}, 耗时: {duration}s")
        print(f"[4] stdout ({len(r.stdout)}字节):")
        print("    " + (r.stdout[:500].replace("\n", "\n    ")))
        if r.stderr:
            print(f"[4] stderr ({len(r.stderr)}字节):")
            print("    " + (r.stderr[:500].replace("\n", "\n    ")))
        if r.returncode == 0 and r.stdout.strip():
            print(f"\n=== ✅ 修复成功! claude {duration}s 秒回 ===")
            return True
        else:
            print(f"\n=== ❌ 仍有问题(但至少不卡死了) ===")
            return False
    except subprocess.TimeoutExpired:
        duration = round(time.time() - start, 2)
        print(f"[4] ❌ 60秒超时,claude 仍卡死")
        return False


def step5_test_without_strict():
    """如果 step4 失败,测试不加 --strict-mcp-config 但加 --mcp-config 空文件"""
    print("\n[5] 备用测试: 只用 --mcp-config 空文件(不加 --strict-mcp-config)...")
    prompt = "回复OK两个字即可,不要做任何其他事。"
    cmd = [
        LUBAN_BIN,
        "--print",
        "--dangerously-skip-permissions",
        "--max-turns", "1",
        "--output-format", "text",
        "--mcp-config", str(EMPTY_MCP_PATH),
        prompt,
    ]
    start = time.time()
    try:
        r = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60,
            encoding="utf-8",
            errors="replace",
            cwd=str(Path.home()),
            stdin=subprocess.DEVNULL,
        )
        duration = round(time.time() - start, 2)
        print(f"[5] 返回码: {r.returncode}, 耗时: {duration}s")
        print(f"[5] stdout: {r.stdout[:300]}")
        if r.stderr:
            print(f"[5] stderr: {r.stderr[:300]}")
        return r.returncode == 0 and bool(r.stdout.strip())
    except subprocess.TimeoutExpired:
        print(f"[5] ❌ 60秒超时")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("修复 claude CLI 卡死问题")
    print("=" * 60)
    step1_backup()
    step2_fix_base_url()
    step3_create_empty_mcp()
    ok = step4_test_claude()
    if not ok:
        ok = step5_test_without_strict()
    print("\n" + "=" * 60)
    if ok:
        print("🎉 最终结果: claude CLI 已能正常响应")
        print("   下一步: 把 --mcp-config + --strict-mcp-config 固化到 luban_repair.py")
    else:
        print("⚠️ 最终结果: 仍有问题,需要进一步排查")
    print("=" * 60)
