#!/usr/bin/env python3
"""深挖 claude CLI 卡点: 备份 settings.json + 临时简化配置 + 测试"""
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

SETTINGS = Path("/home/simon/.claude/settings.json")
BACKUP = Path("/home/simon/.claude/settings.json.bak.debug-20260630")

print("=" * 60)
print("深挖 claude CLI 卡点")
print("=" * 60)

# 1. 备份原配置
print("\n【1】备份原 settings.json")
if not BACKUP.exists():
    shutil.copy2(SETTINGS, BACKUP)
    print(f"  ✓ 已备份到: {BACKUP}")
else:
    print(f"  - 备份已存在: {BACKUP}")

# 2. 读原配置
print("\n【2】读原 settings.json")
orig = json.loads(SETTINGS.read_text(encoding="utf-8"))
print(f"  顶层字段: {list(orig.keys())}")
print(f"  env 字段: {list(orig.get('env', {}).keys())}")
print(f"  hooks: {list(orig.get('hooks', {}).keys())}")
print(f"  statusLine: {'有' if orig.get('statusLine') else '无'}")

# 3. 构造简化配置(禁用 hooks + statusLine, 统一 base_url 到 101:18721)
print("\n【3】构造简化配置(禁 hooks + 禁 statusLine + 统一 base_url)")
simplified = json.loads(json.dumps(orig))  # 深拷贝
# 禁用 hooks
simplified["hooks"] = {}
# 禁用 statusLine
simplified.pop("statusLine", None)
# 统一 env.ANTHROPIC_BASE_URL 到 101:18721(和顶层 base_url 一致)
if "env" in simplified:
    simplified["env"]["ANTHROPIC_BASE_URL"] = "http://192.168.0.101:18721"
# 保留 permissions/env/其他
SETTINGS.write_text(json.dumps(simplified, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"  ✓ 已写入简化配置")
print(f"  - hooks: {simplified.get('hooks')}")
print(f"  - statusLine: {simplified.get('statusLine')}")
print(f"  - env.ANTHROPIC_BASE_URL: {simplified.get('env', {}).get('ANTHROPIC_BASE_URL')}")
print(f"  - 顶层 base_url: {simplified.get('base_url')}")

# 4. 测试 claude CLI
print("\n【4】测试 claude CLI (max-turns=1, 30秒超时)")
cmd = [
    "claude", "--print", "--dangerously-skip-permissions",
    "--max-turns", "1", "--output-format", "text",
    "请只回复一个字: 好"
]
print(f"  命令: {' '.join(cmd)}")
start = time.time()
try:
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30,
                       encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    duration = round(time.time() - start, 2)
    print(f"  ✓ 返回: rc={r.returncode}, 耗时={duration}s")
    print(f"  stdout({len(r.stdout)}字符): {r.stdout[:500]!r}")
    print(f"  stderr({len(r.stderr)}字符): {r.stderr[:500]!r}")
except subprocess.TimeoutExpired:
    duration = round(time.time() - start, 2)
    print(f"  ✗ 超时({duration}s无响应)")
except Exception as e:
    duration = round(time.time() - start, 2)
    print(f"  ✗ 异常({duration}s): {e}")

# 5. 如果还超时,试试完全最小化配置(只留 api_key + base_url)
print("\n【5】如果上面还超时,试完全最小化配置")
minimal = {
    "env": {
        "ANTHROPIC_AUTH_TOKEN": orig.get("env", {}).get("ANTHROPIC_AUTH_TOKEN", ""),
        "ANTHROPIC_BASE_URL": "http://192.168.0.101:18721",
        "ANTHROPIC_MODEL": "astron-code-latest",
    },
    "skipDangerousModePermissionPrompt": True,
    "permissions": {"allow": ["Bash(*)", "Read", "Write", "Edit"], "deny": []},
    "base_url": "http://192.168.0.101:18721",
    "api_key": orig.get("api_key", ""),
    "model": "astron-code-latest",
}
SETTINGS.write_text(json.dumps(minimal, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"  ✓ 已写入最小化配置")
print(f"  - 只留 env(AUTH_TOKEN/BASE_URL/MODEL) + permissions + base_url + api_key + model")

start = time.time()
try:
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30,
                       encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    duration = round(time.time() - start, 2)
    print(f"  ✓ 返回: rc={r.returncode}, 耗时={duration}s")
    print(f"  stdout({len(r.stdout)}字符): {r.stdout[:500]!r}")
    print(f"  stderr({len(r.stderr)}字符): {r.stderr[:500]!r}")
except subprocess.TimeoutExpired:
    duration = round(time.time() - start, 2)
    print(f"  ✗ 还是超时({duration}s) → 问题不在 settings.json,在 claude CLI 本身或其他位置")
except Exception as e:
    duration = round(time.time() - start, 2)
    print(f"  ✗ 异常({duration}s): {e}")

# 6. 恢复原配置
print("\n【6】恢复原 settings.json")
shutil.copy2(BACKUP, SETTINGS)
print(f"  ✓ 已恢复原配置")

print("\n" + "=" * 60)
print("诊断完成 - 根据上面结果判断卡点")
print("=" * 60)
