#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""l1_demote.py — L1→L2 老化下放

将衰减分数低于阈值的胶囊从 memories/ 移到 memories/trash/。
移动前生成报告，支持 dry-run 模式。
trash/ 保留30天后才真正删除（由 l3_gc.py 处理）。

用法:
    python l1_demote.py --dry-run     # 只看不下放
    python l1_demote.py               # 执行下放
    python l1_demote.py --pinned-only # 只处理非pinned的
"""
import sys
import shutil
import argparse
from pathlib import Path
from datetime import datetime

# 复用已有模块
sys.path.insert(0, str(Path(__file__).parent))
from decay import scan_capsules, ARCHIVE_THRESHOLD
from mem_lock import atomic_append

MEMORIES_DIR = Path("/home/simon/.hermes/memories")
TRASH_DIR = MEMORIES_DIR / "trash"
DECAY_LOG = MEMORIES_DIR / "decay_log.md"

def demote(dry_run=True, skip_pinned=True):
    """扫描胶囊，将低分的移到trash/"""
    if not TRASH_DIR.exists():
        TRASH_DIR.mkdir(parents=True)
    
    capsules = scan_capsules(MEMORIES_DIR)
    candidates = []
    
    for path, created, decay_type, weight, profile in capsules:
        if weight >= ARCHIVE_THRESHOLD:
            continue
        
        # pinned检查
        if skip_pinned:
            try:
                content = path.read_text(encoding="utf-8")
                if "pinned: true" in content or "pinned:true" in content:
                    continue
            except Exception:
                pass
        
        candidates.append((path, created, decay_type, weight))
    
    if not candidates:
        print("没有需要下放的胶囊")
        return 0
    
    print(f"找到 {len(candidates)} 个归档候选 (weight < {ARCHIVE_THRESHOLD}):")
    print(f"{'文件名':<45} {'创建':<12} {'类型':<12} {'weight':<8}")
    print("-" * 80)
    
    for path, created, decay_type, weight in candidates:
        print(f"{path.name:<45} {created:<12} {decay_type:<12} {weight:<8.3f}")
    
    if dry_run:
        print(f"\n[dry-run] 未实际移动。去掉 --dry-run 执行下放。")
        return 0
    
    # 实际下放
    moved = 0
    log_entries = []
    for path, created, decay_type, weight in candidates:
        dest = TRASH_DIR / path.name
        try:
            shutil.move(str(path), str(dest))
            moved += 1
            log_entries.append(f"- {datetime.now().strftime('%Y-%m-%d %H:%M')} | {path.name} | {decay_type} | weight={weight:.3f} | → trash/")
        except Exception as e:
            print(f"  ✗ 移动失败 {path.name}: {e}")
    
    # 记录下放日志
    if log_entries:
        log_text = f"\n## L1→L2 下放 {datetime.now().strftime('%Y-%m-%d %H:%M')}\n" + "\n".join(log_entries) + "\n"
        try:
            atomic_append(str(DECAY_LOG), log_text)
        except Exception:
            pass
    
    print(f"\n✓ 已下放 {moved}/{len(candidates)} 个胶囊到 trash/")
    print(f"  trash/ 保留30天后由 l3_gc.py 清理")
    return 0

# v2.1: 永不自动归档的白名单
WHITELIST_PATTERNS = [
    "shared-", "iron-rule", "iron_rule", "shared_rules",
    "USER.md", "MEMORY.md", "INDEX.md", "decay-report-",
    "memory_digest", "SOUL", "AGENTS",
]

def is_whitelisted(filename: str) -> bool:
    """检查文件是否在白名单中(永不自动归档)"""
    for pattern in WHITELIST_PATTERNS:
        if pattern in filename:
            return True
    return False

# v2.1: 自动模式阈值 (比手动模式更保守)
AUTO_ARCHIVE_THRESHOLD = 0.01  # weight<0.01才自动移


def main():
    parser = argparse.ArgumentParser(description="L1→L2 老化下放")
    parser.add_argument("--dry-run", action="store_true", help="只看不下放")
    parser.add_argument("--no-skip-pinned", action="store_true", help="不跳过pinned标记的胶囊")
    parser.add_argument("--auto", action="store_true", help="v2.1: 自动模式(weight<0.01才移,白名单保护)")
    args = parser.parse_args()

    if args.auto:
        # v2.1自动模式: 更保守的阈值+白名单保护
        return demote_auto()

    return demote(dry_run=args.dry_run, skip_pinned=not args.no_skip_pinned)


def demote_auto():
    """v2.1自动下放: weight<0.01才移trash, 白名单永不动"""
    if not TRASH_DIR.exists():
        TRASH_DIR.mkdir(parents=True)

    capsules = scan_capsules(MEMORIES_DIR)
    candidates = []

    for path, created, decay_type, weight, profile in capsules:
        # 白名单保护
        if is_whitelisted(path.name):
            continue
        # 只有极低weight才自动移
        if weight >= AUTO_ARCHIVE_THRESHOLD:
            continue
        # pinned检查
        try:
            content = path.read_text(encoding="utf-8")
            if "pinned: true" in content or "pinned:true" in content:
                continue
        except Exception:
            pass

        candidates.append((path, created, decay_type, weight))

    if not candidates:
        print("[auto] 没有需要自动下放的胶囊")
        return 0

    print(f"[auto] 找到 {len(candidates)} 个极低weight胶囊(weight<{AUTO_ARCHIVE_THRESHOLD}):")

    moved = 0
    log_entries = []
    for path, created, decay_type, weight in candidates:
        dest = TRASH_DIR / path.name
        try:
            shutil.move(str(path), str(dest))
            moved += 1
            log_entries.append(f"- {datetime.now().strftime('%Y-%m-%d %H:%M')} | [auto] {path.name} | {decay_type} | weight={weight:.4f} | -> trash/")
            print(f"  [auto] moved: {path.name} (weight={weight:.4f})")
        except Exception as e:
            print(f"  [auto] FAIL: {path.name}: {e}")

    if log_entries:
        log_text = f"\n## L1->L2 自动下放 {datetime.now().strftime('%Y-%m-%d %H:%M')}\n" + "\n".join(log_entries) + "\n"
        try:
            atomic_append(str(DECAY_LOG), log_text)
        except Exception:
            pass

    print(f"[auto] 下放 {moved}/{len(candidates)} 个胶囊到 trash/")
    return 0

if __name__ == "__main__":
    sys.exit(main())
