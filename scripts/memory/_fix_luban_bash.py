#!/usr/bin/env python3
"""
修鲁班 Bash 参数 bug
方案: 临时禁用所有 Bash hook,测鲁班能不能调 Bash
如果能用,再逐个加回找元凶
"""
import json
import subprocess
import time
import shutil
from pathlib import Path

SETTINGS = Path("/home/simon/.claude/settings.json")
BACKUP = Path("/home/simon/.claude/settings.json.bak.bash-hook-fix")


def step1_backup():
    print("[1] 备份 settings.json")
    if not BACKUP.exists():
        shutil.copy2(SETTINGS, BACKUP)
        print(f"    -> {BACKUP}")
    else:
        print("    备份已存在")


def step2_disable_bash_hooks():
    """禁用所有 Bash hook (保留其他 hook)"""
    print("\n[2] 禁用所有 Bash hook")
    d = json.loads(SETTINGS.read_text(encoding="utf-8"))
    pre = d.get("hooks", {}).get("PreToolUse", [])
    original_count = sum(1 for h in pre if "Bash" in (h.get("matcher") or ""))
    # 只保留非 Bash 的 hook
    new_pre = [h for h in pre if "Bash" not in (h.get("matcher") or "")]
    d["hooks"]["PreToolUse"] = new_pre
    SETTINGS.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"    移除 {original_count} 个 Bash hook,保留 {len(new_pre)} 个非 Bash hook")


def step3_test_luban_bash():
    """测鲁班能不能调 Bash"""
    print("\n[3] 测鲁班调 Bash (让鲁班执行 echo OK)")
    prompt = "请用 Bash 工具执行命令: echo LUBAN_BASH_TEST_OK,然后告诉我执行结果"
    cmd = [
        "/usr/local/bin/claude",
        "--print",
        "--dangerously-skip-permissions",
        "--max-turns", "3",
        "--output-format", "text",
        "--",
        prompt,
    ]
    start = time.time()
    try:
        r = subprocess.run(
            cmd, capture_output=True, text=True, timeout=90,
            encoding="utf-8", errors="replace",
            cwd=str(Path.home()), stdin=subprocess.DEVNULL,
        )
        dur = round(time.time() - start, 2)
        print(f"    rc={r.returncode}, {dur}s")
        print(f"    stdout: {r.stdout[:500]}")
        if r.stderr:
            print(f"    stderr: {r.stderr[:300]}")
        # 判断成功:回复里包含 LUBAN_BASH_TEST_OK
        return "LUBAN_BASH_TEST_OK" in r.stdout, r.stdout
    except subprocess.TimeoutExpired:
        print(f"    ❌ 90s 超时")
        return False, ""


def step4_test_each_hook(original_hooks):
    """逐个加回 hook 测试"""
    print("\n[4] 逐个加回 Bash hook 找元凶")
    for idx, hook in enumerate(original_hooks):
        matcher = hook.get("matcher", "")
        if "Bash" not in matcher:
            continue
        hook_cmds = [h.get("command", "?") for h in hook.get("hooks", [])]
        print(f"\n  加回 #{idx}: matcher={matcher}")
        for c in hook_cmds:
            print(f"    command: {c[:80]}")
        # 加回这一个 hook
        d = json.loads(SETTINGS.read_text(encoding="utf-8"))
        pre = d.get("hooks", {}).get("PreToolUse", [])
        pre.append(hook)
        d["hooks"]["PreToolUse"] = pre
        SETTINGS.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        # 测
        ok, _ = step3_test_luban_bash()
        if ok:
            print(f"    ✓ 这个 hook 没问题")
        else:
            print(f"    ❌ 这个 hook 吞了参数! 元凶!")
            # 移除这个 hook
            d = json.loads(SETTINGS.read_text(encoding="utf-8"))
            pre = d.get("hooks", {}).get("PreToolUse", [])
            pre.pop()
            d["hooks"]["PreToolUse"] = pre
            SETTINGS.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
            return hook, hook_cmds
    return None, []


if __name__ == "__main__":
    print("=" * 60)
    print("修鲁班 Bash 参数 bug")
    print("=" * 60)
    step1_backup()
    # 保存原始 Bash hooks
    d = json.loads(SETTINGS.read_text(encoding="utf-8"))
    original_bash_hooks = [h for h in d.get("hooks", {}).get("PreToolUse", []) if "Bash" in (h.get("matcher") or "")]
    print(f"\n原始 Bash hook 数: {len(original_bash_hooks)}")

    step2_disable_bash_hooks()
    ok, resp = step3_test_luban_bash()
    if not ok:
        print("\n⚠️ 禁用所有 Bash hook 后还是不行,说明不是 hook 的问题")
        print("    可能是 claude CLI 本身的 bug,或权限层问题")
        # 恢复
        shutil.copy2(BACKUP, SETTINGS)
        print("    已恢复 settings.json")
    else:
        print("\n✓ 禁用所有 Bash hook 后鲁班能调 Bash 了!")
        print("   开始逐个加回找元凶...")
        culprit, cmds = step4_test_each_hook(original_bash_hooks)
        print("\n" + "=" * 60)
        if culprit:
            print(f"🎉 找到元凶!")
            for c in cmds:
                print(f"  {c}")
            print("\n已永久禁用这个 hook,其他 hook 保留")
        else:
            print("所有 hook 都没问题?这很奇怪")
        print("=" * 60)
