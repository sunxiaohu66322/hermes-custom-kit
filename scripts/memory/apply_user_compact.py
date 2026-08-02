# -*- coding: utf-8 -*-
"""
用 file_lock 保护写入根目录 USER.md(精简版)
"""
import sys
import shutil
from pathlib import Path

sys.path.insert(0, r"/home/simon/.hermes\scripts\memory")
from file_lock import FileLock

USER_PATH = Path(r"/home/simon/.hermes\USER.md")
COMPACT_PATH = Path(r"/home/simon/.hermes\scripts\memory\_tmp_user_compact.md")
LOCK_PATH = Path(r"/home/simon/.hermes\USER.lock")

print("用 file_lock 保护写入 USER.md...")
with FileLock(LOCK_PATH, timeout=10.0):
    # 备份原文件
    backup = USER_PATH.parent / "USER.md.bak.20260628"
    shutil.copy2(USER_PATH, backup)
    print(f"  ✅ 原文件已备份: {backup}")

    # 读精简版
    compact = COMPACT_PATH.read_text(encoding="utf-8")

    # 写入 USER.md
    USER_PATH.write_text(compact, encoding="utf-8")
    print(f"  ✅ USER.md 已更新,字符数: {len(compact)}")

# 清理临时文件
COMPACT_PATH.unlink()
print(f"  ✅ 临时文件已清理: {COMPACT_PATH}")

print()
print("完成!接下来跑 validate_l0.py 校验。")
