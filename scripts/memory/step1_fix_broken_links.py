"""Step1: 修复 memories 胶囊中的"详情->"断链指针

修复内容(经全盘验证后确认的3处断链):
  1. tr-task-pipeline-system.md:17
     sentinel.py 实际在 task_pipeline/ 下(不在 memories/);A0472.md 全盘不存在
  2. cx-zcode-memory-system-build.md:36
     compress_capsules.py 不存在(会话性描述,无法定位文件)
  3. cx-zcode-memory-system-build.md:44
     deepseek-review skill 不存在;文中第43行明确提到 deepseek-adversary,应为笔误

不修(已知断链,留给主人决定):
  - hm-demotion-notice.md:19  -> TRAE-NIGHT-TASK-BOOK.md 任务6
  - tr-test-co-governance.md:17 -> TRAE-NIGHT-TASK-BOOK.md 任务5

执行方式: python /home/simon/.hermes\scripts\memory\step1_fix_broken_links.py
"""
from __future__ import annotations

import sys
from pathlib import Path

# 加入本目录到 sys.path,以便 import file_lock
SCRIPT_DIR = Path(__file__).parent
sys.path.insert(0, str(SCRIPT_DIR))
from file_lock import with_index_lock  # noqa: E402

MEMORIES_DIR = Path(r"/home/simon/.hermes\memories")

# (文件名, 旧字符串, 新字符串, 说明)
FIXES = [
    (
        "tr-task-pipeline-system.md",
        "- 详情->: memories/tr-task-sniffer-llm-pitfall.md, sentinel.py, A0472.md",
        "- 详情->: memories/tr-task-sniffer-llm-pitfall.md, task_pipeline/sentinel.py, [A0472.md 详情缺失,需手工补]",
        "sentinel.py 实际在 task_pipeline/(非 memories/);A0472.md 全盘不存在",
    ),
    (
        "cx-zcode-memory-system-build.md",
        "- 详情->: 本次会话(2026-06-21) compress_capsules.py 从内联改文件即解决",
        "- 详情->: [详情缺失,需手工补] 2026-06-21 会话 compress_capsules.py 从内联改文件即解决(脚本已不在)",
        "compress_capsules.py 不存在;会话性描述,无法定位文件",
    ),
    (
        "cx-zcode-memory-system-build.md",
        "- 详情->: 本次会话 deepseek-review skill 的接入",
        "- 详情->: 本次会话 deepseek-adversary skill 的接入 (skills/deepseek-adversary/SKILL.md)",
        "deepseek-review skill 不存在;deepseek-adversary 存在(文中第43行已提及),应为笔误",
    ),
]


def apply_fixes() -> list[dict]:
    """在 with_index_lock 保护下执行所有修复

    返回每处修复的结果列表。
    """
    results = []
    for fname, old, new, note in FIXES:
        fpath = MEMORIES_DIR / fname
        rec = {"file": fname, "old": old, "new": new, "note": note, "ok": False, "err": ""}
        if not fpath.exists():
            rec["err"] = f"文件不存在: {fpath}"
            results.append(rec)
            continue
        content = fpath.read_text(encoding="utf-8")
        count = content.count(old)
        if count == 0:
            rec["err"] = "未找到旧字符串(可能已修复或文本不一致)"
            results.append(rec)
            continue
        if count > 1:
            rec["err"] = f"旧字符串出现 {count} 次,非唯一,跳过(需人工核对)"
            results.append(rec)
            continue
        content = content.replace(old, new, 1)
        fpath.write_text(content, encoding="utf-8")
        rec["ok"] = True
        results.append(rec)
    return results


def main() -> int:
    print("=" * 60)
    print("Step1: 修复 memories 胶囊中的详情-> 断链指针")
    print("=" * 60)
    print(f"待修复: {len(FIXES)} 处")
    print(f"修复策略: 在 with_index_lock() 保护下做精确字符串替换")
    print()

    print("[1/2] 抢占 INDEX.lock 全局写锁...")
    with with_index_lock(timeout=30.0):
        print("    锁已获取 ✓")
        print("[2/2] 执行修复...")
        results = apply_fixes()

    print()
    print("=" * 60)
    print("修复结果")
    print("=" * 60)
    ok_cnt = 0
    fail_cnt = 0
    for i, r in enumerate(results, 1):
        status = "✓ 修复成功" if r["ok"] else "✗ 跳过"
        print(f"\n[{i}] {status}")
        print(f"    文件:   {r['file']}")
        print(f"    原指针: {r['old']}")
        print(f"    新指针: {r['new']}")
        print(f"    原因:   {r['note']}")
        if not r["ok"]:
            print(f"    错误:   {r['err']}")
        if r["ok"]:
            ok_cnt += 1
        else:
            fail_cnt += 1

    print()
    print("=" * 60)
    print(f"汇总: 成功 {ok_cnt} / 失败 {fail_cnt} / 总计 {len(results)}")
    print("=" * 60)
    return 0 if fail_cnt == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
