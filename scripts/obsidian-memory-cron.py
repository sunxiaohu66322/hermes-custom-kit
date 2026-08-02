#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""daily_obsidian_sync.py — 每日凌晨1点复盘同步

扫描当天 memories/daily/YYYY-MM-DD.md + 新增胶囊，
同步到 Obsidian 10-AI互动库/04-知识沉淀/daily/ 目录。
同时更新 05-任务索引/ 里的索引。

用法: python daily_obsidian_sync.py [--date YYYY-MM-DD]
不传 --date 则用今天。
"""
import sys, os, json, shutil
from datetime import datetime, timedelta
from pathlib import Path

# 路径配置
MEMORIES_DIR = Path(r"I:\.hermes\memories")
DAILY_DIR = MEMORIES_DIR / "daily"
OBSIDIAN_BASE = Path(r"G:\Users\Administrator\Documents\BaiduSyncdisk\obsidian\10-AI互动库")
OBSIDIAN_DAILY = OBSIDIAN_BASE / "04-知识沉淀" / "daily"
OBSIDIAN_INDEX = OBSIDIAN_BASE / "05-任务索引"
INDEX_FILE = MEMORIES_DIR / "INDEX.md"

def get_target_date():
    """从命令行获取日期，默认今天"""
    if "--date" in sys.argv:
        idx = sys.argv.index("--date")
        return sys.argv[idx + 1]
    return datetime.now().strftime("%Y-%m-%d")

def sync_daily_file(date_str):
    """同步当天的 daily md 到 Obsidian"""
    src = DAILY_DIR / f"{date_str}.md"
    if not src.exists():
        print(f"[SKIP] 当天无 daily 文件: {src}")
        return 0
    
    OBSIDIAN_DAILY.mkdir(parents=True, exist_ok=True)
    dst = OBSIDIAN_DAILY / f"{date_str}.md"
    
    # 读取并加 frontmatter
    content = src.read_text(encoding="utf-8", errors="replace")
    if not content.startswith("---"):
        content = f"---\ndate: {date_str}\ntype: daily-memory-sync\n---\n\n{content}"
    
    dst.write_text(content, encoding="utf-8")
    print(f"[OK] 同步 daily: {dst}")
    return 1

def sync_new_capsules(date_str):
    """同步当天新增/修改的胶囊到 Obsidian"""
    obs_capsule_dir = OBSIDIAN_BASE / "04-知识沉淀" / "capsules"
    obs_capsule_dir.mkdir(parents=True, exist_ok=True)
    
    count = 0
    # 找当天修改的胶囊
    target_date = datetime.strptime(date_str, "%Y-%m-%d")
    for f in MEMORIES_DIR.glob("*.md"):
        if f.name.startswith("INDEX") or f.name.startswith("MEMORY"):
            continue
        mtime = datetime.fromtimestamp(f.stat().st_mtime)
        if mtime.date() == target_date.date():
            dst = obs_capsule_dir / f.name
            shutil.copy2(f, dst)
            count += 1
    
    if count:
        print(f"[OK] 同步 {count} 个胶囊到 Obsidian")
    else:
        print(f"[INFO] 当天无新增/修改胶囊")
    return count

def update_obsidian_index(date_str, daily_count, capsule_count):
    """更新 Obsidian 任务索引"""
    OBSIDIAN_INDEX.mkdir(parents=True, exist_ok=True)
    index_file = OBSIDIAN_INDEX / "daily-sync-log.md"
    
    entry = f"| {date_str} | daily={daily_count} capsules={capsule_count} | {datetime.now().strftime('%H:%M')} |\n"
    
    if not index_file.exists():
        index_file.write_text(
            f"# 每日记忆同步日志\n\n"
            f"| 日期 | 同步内容 | 时间 |\n"
            f"|------|----------|------|\n{entry}",
            encoding="utf-8"
        )
    else:
        with open(index_file, "a", encoding="utf-8") as f:
            f.write(entry)
    print(f"[OK] 更新同步日志: {index_file}")

def main():
    date_str = get_target_date()
    print(f"=== Obsidian 每日记忆同步 {date_str} ===")
    print(f"  memories: {MEMORIES_DIR}")
    print(f"  obsidian: {OBSIDIAN_BASE}")
    print()
    
    daily_count = sync_daily_file(date_str)
    capsule_count = sync_new_capsules(date_str)
    update_obsidian_index(date_str, daily_count, capsule_count)
    
    print()
    print(f"=== 完成 ===")
    print(f"  daily 同步: {daily_count}")
    print(f"  capsule 同步: {capsule_count}")

if __name__ == "__main__":
    main()
