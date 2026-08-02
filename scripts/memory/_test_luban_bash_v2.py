#!/usr/bin/env python3
"""直接测鲁班调 Bash, max-turns=10, 看完整回复"""
import subprocess
import time
from pathlib import Path

DEBUG_LOG = Path("/tmp/luban_bash_debug.log")

prompt = """请用 Bash 工具执行命令: echo LUBAN_BASH_TEST_OK

执行完后告诉我结果。如果 Bash 工具报错,把错误信息原文告诉我。"""

cmd = [
    "/usr/local/bin/claude",
    "--print",
    "--dangerously-skip-permissions",
    "--max-turns", "10",
    "--output-format", "text",
    "--debug-file", str(DEBUG_LOG),
    "--",
    prompt,
]
print(f"[测] 调鲁班 (max-turns=10, debug log)")
start = time.time()
try:
    r = subprocess.run(
        cmd, capture_output=True, text=True, timeout=120,
        encoding="utf-8", errors="replace",
        cwd=str(Path.home()), stdin=subprocess.DEVNULL,
    )
    dur = round(time.time() - start, 2)
    print(f"rc={r.returncode}, {dur}s")
    print(f"\n=== 完整 stdout ===")
    print(r.stdout)
    if r.stderr:
        print(f"\n=== stderr ===")
        print(r.stderr[:500])
except subprocess.TimeoutExpired:
    print(f"❌ 120s 超时")

print(f"\n=== debug log 最后 60 行 ===")
if DEBUG_LOG.exists():
    lines = DEBUG_LOG.read_text(encoding="utf-8", errors="replace").splitlines()
    for line in lines[-60:]:
        print(line)
