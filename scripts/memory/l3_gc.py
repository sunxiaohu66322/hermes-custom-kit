#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""l3_gc.py — L3 policies 垃圾回收

清理 Memos DB 里空洞/无用的 policies，移到 trash/ 保留30天后删除。

GC 策略:
1. 黑名单匹配: policy 文本命中黑名单模板 → 标记删除
2. 空洞检测: content 长度 < 20 字符 或全是占位符 → 标记删除
3. 重复检测: 内容完全相同的 policy → 保留最新一条
4. dry-run: 默认只出报告不删，加 --execute 才真删

用法:
    python l3_gc.py                # dry-run，只出报告
    python l3_gc.py --execute      # 真删，移到 trash/
    python l3_gc.py --json         # 输出 JSON
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

try:
    from paths import HERMES_ROOT, MEMOS_DB, TRASH_DIR
except ImportError:
    HERMES_ROOT = Path(r"/home/simon/.hermes")
    MEMOS_DB = HERMES_ROOT / "memos.db"
    TRASH_DIR = HERMES_ROOT / "memories" / "trash"
RETENTION_DAYS = 30

# 空洞模板黑名单（匹配这些模式的 policy 标记删除）
GARBAGE_PATTERNS = [
    "TODO",
    "todo",
    "placeholder",
    "PLACEHOLDER",
    "待补充",
    "待完善",
    "...",
    "N/A",
    "null",
    "None",
    "undefined",
    "{{",
    "}}",
    "<template",
    "示例内容",
]


def connect_db():
    """连接 Memos DB（WSL 跨盘用 immutable 模式读，写时复制到本地）"""
    if not MEMOS_DB.exists():
        return None
    # 尝试直接连接（Windows 侧 OK）
    try:
        conn = sqlite3.connect(str(MEMOS_DB))
        conn.row_factory = sqlite3.Row
        # 测试读
        conn.execute("SELECT count(*) FROM policies").fetchone()
        return conn
    except sqlite3.OperationalError as e:
        if "I/O" in str(e) or "disk" in str(e):
            # WSL 跨盘写问题：复制到本地
            import shutil, tempfile
            tmp = Path(tempfile.gettempdir()) / "memos_gc_copy.db"
            shutil.copy2(str(MEMOS_DB), str(tmp))
            conn = sqlite3.connect(str(tmp))
            conn.row_factory = sqlite3.Row
            return conn
        raise


def scan_policies(conn):
    """扫描所有 policies，返回 [{id, content, created, reason}, ...]"""
    policies = []
    try:
        # 先看表结构
        cursor = conn.execute("PRAGMA table_info(policies)")
        columns = [row[1] for row in cursor.fetchall()]
        
        # 构建查询
        content_col = "content" if "content" in columns else columns[1] if len(columns) > 1 else "*"
        id_col = "id" if "id" in columns else columns[0]
        
        cursor = conn.execute(f"SELECT {id_col}, {content_col} FROM policies")
        rows = cursor.fetchall()
    except sqlite3.Error as e:
        print(f"WARN: 无法读取 policies 表: {e}")
        return policies

    seen_content = {}
    for row in rows:
        row_dict = dict(row)
        pid = row_dict.get("id")
        content = str(row_dict.get("content", ""))
        
        reason = None
        
        # 1. 空洞检测
        if len(content.strip()) < 20:
            reason = "too_short"
        elif content.strip() in ("...", "N/A", "null", "None", "undefined"):
            reason = "placeholder"
        
        # 2. 黑名单匹配
        if not reason:
            for pattern in GARBAGE_PATTERNS:
                if pattern in content and len(content.strip()) < 50:
                    reason = f"garbage_pattern:{pattern}"
                    break
        
        # 3. 重复检测
        if not reason:
            content_key = content.strip()
            if content_key in seen_content:
                reason = "duplicate"
            else:
                seen_content[content_key] = pid
        
        if reason:
            policies.append({"id": pid, "content": content[:200], "reason": reason})
    
    return policies


def execute_gc(conn, candidates):
    """执行 GC：把候选 policies 从 DB 删除，备份到 trash/"""
    TRASH_DIR.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    trash_file = TRASH_DIR / f"l3_gc_{timestamp}.jsonl"
    
    deleted = 0
    with open(trash_file, "w", encoding="utf-8") as f:
        for item in candidates:
            # 写到 trash
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
            # 从 DB 删除
            try:
                conn.execute("DELETE FROM policies WHERE id = ?", (item["id"],))
                deleted += 1
            except sqlite3.Error as e:
                print(f"WARN: 删除 policy {item['id']} 失败: {e}")
    
    conn.commit()
    return deleted, trash_file


def clean_old_trash():
    """清理超过 RETENTION_DAYS 天的 trash 文件"""
    if not TRASH_DIR.exists():
        return 0
    
    cutoff = datetime.now() - timedelta(days=RETENTION_DAYS)
    cleaned = 0
    
    for f in TRASH_DIR.glob("*.jsonl"):
        mtime = datetime.fromtimestamp(f.stat().st_mtime)
        if mtime < cutoff:
            f.unlink()
            cleaned += 1
    
    return cleaned


def main(argv=None):
    parser = argparse.ArgumentParser(description="L3 policies 垃圾回收")
    parser.add_argument("--execute", action="store_true", help="真删（默认 dry-run）")
    parser.add_argument("--json", action="store_true", help="JSON 输出")
    args = parser.parse_args(argv)
    
    conn = connect_db()
    if conn is None:
        msg = f"Memos DB 不存在: {MEMOS_DB}"
        if args.json:
            print(json.dumps({"error": msg}))
        else:
            print(msg)
        return 1
    
    candidates = scan_policies(conn)
    
    if args.execute and candidates:
        deleted, trash_file = execute_gc(conn, candidates)
        cleaned = clean_old_trash()
    else:
        deleted = 0
        trash_file = None
        cleaned = 0
    
    conn.close()
    
    # 清理过期 trash（dry-run 也清理过期的）
    if not args.execute:
        cleaned = clean_old_trash()
    
    result = {
        "total_scanned": len(candidates),
        "deleted": deleted,
        "dry_run": not args.execute,
        "trash_file": str(trash_file) if trash_file else None,
        "old_trash_cleaned": cleaned,
        "candidates": candidates[:20],  # 只显示前20条
    }
    
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("=" * 60)
        print("L3 Policies 垃圾回收报告")
        print("=" * 60)
        print(f"扫描候选: {result['total_scanned']} 条")
        if args.execute:
            print(f"已删除: {deleted} 条")
            print(f"备份到: {trash_file}")
        else:
            print("【DRY-RUN】加 --execute 执行删除")
        print(f"过期 trash 清理: {cleaned} 个文件")
        print()
        for i, c in enumerate(candidates[:10]):
            print(f"  [{c['reason']}] id={c['id']} content={c['content'][:60]}...")
        if len(candidates) > 10:
            print(f"  ...还有 {len(candidates)-10} 条")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
