# -*- coding: utf-8 -*-
"""
memos.db VACUUM 优化脚本 (写操作)

流程:
  1. 记录 VACUUM 前大小
  2. 执行 VACUUM
  3. 记录 VACUUM 后大小
  4. 算出回收 MB

VACUUM 会重建整个数据库文件,同时优化 traces 和 policies 两张表。
如果 db 被占用 (例如 Memos 服务在跑),VACUUM 会抛 database is locked,不强杀进程。
"""
import sqlite3
import os
import sys
import traceback

DB_PATH = r"/home/simon/.hermes\memos-plugin\data\memos.db"


def fmt_bytes(n: int) -> str:
    mb = n / (1024 * 1024)
    return f"{n} 字节 ({mb:.2f} MB)"


def main():
    if not os.path.exists(DB_PATH):
        print(f"错误: 找不到数据库 {DB_PATH}")
        sys.exit(1)

    before = os.path.getsize(DB_PATH)
    print(f"VACUUM 前大小: {fmt_bytes(before)}")

    try:
        # 普通连接 (非只读),执行 VACUUM
        # VACUUM 需要独占写锁
        conn = sqlite3.connect(DB_PATH, timeout=30)
        try:
            conn.execute("PRAGMA journal_mode=DELETE")  # VACUUM 要求非 WAL 或临时切回
            conn.execute("VACUUM")
            conn.commit()
        finally:
            conn.close()
        print("VACUUM 执行成功")
    except sqlite3.OperationalError as e:
        print(f"VACUUM 失败 (OperationalError): {e}")
        print("可能原因: 数据库被占用 (Memos 服务在跑) 或文件锁未释放")
        sys.exit(2)
    except Exception:
        print(f"VACUUM 失败 (其他异常):")
        traceback.print_exc()
        sys.exit(3)

    after = os.path.getsize(DB_PATH)
    reclaimed = before - after
    print(f"VACUUM 后大小: {fmt_bytes(after)}")
    print(f"回收空间: {fmt_bytes(reclaimed) if reclaimed >= 0 else '负数(异常)'}")
    if reclaimed > 0:
        print(f"回收率: {reclaimed / before * 100:.1f}%")


if __name__ == "__main__":
    main()
