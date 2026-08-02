#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mem_lock.py — 记忆文件原子写入工具（并发安全）

防止多个 AI 实例（Hermes + 多个 Claude Code）同时写记忆文件丢数据。
这是 facts.json 历史并发写入漏洞的预防层。

用法（命令行）:
    python mem_lock.py write <目标文件> <内容文件>
    python mem_lock.py append <目标文件> <内容文件>

用法（作为模块，推荐）:
    from mem_lock import atomic_write, atomic_append
    atomic_write("path/to/file.md", "content")
"""
import os
import sys
import time
from pathlib import Path

LOCK_TIMEOUT = 30        # 锁最长持有秒数（防持有者崩溃后死锁）
LOCK_RETRY_INTERVAL = 0.2


def _acquire_lock(lock_path):
    """获取文件锁。原子 O_CREAT|O_EXCL 创建锁文件，超时返回None。"""
    deadline = time.time() + LOCK_TIMEOUT
    while time.time() < deadline:
        try:
            fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return lock_path
        except FileExistsError:
            # 清理过期锁（持有者崩溃）
            try:
                if time.time() - os.path.getmtime(lock_path) > LOCK_TIMEOUT:
                    os.remove(lock_path)
                    continue
            except OSError:
                pass
            time.sleep(LOCK_RETRY_INTERVAL)
    return None


def _release_lock(lock_path):
    try:
        os.remove(lock_path)
    except OSError:
        pass


def atomic_write(filepath, content, encoding="utf-8"):
    """原子写入：锁 → 写临时文件 → os.replace 替换 → 解锁。

    os.replace 是原子操作（同卷内），即使中途崩溃也不会产生半截文件。
    """
    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)
    lock_path = str(filepath) + ".lock"

    lock = _acquire_lock(lock_path)
    if not lock:
        raise TimeoutError(f"获取锁超时({LOCK_TIMEOUT}s): {filepath}")
    try:
        tmp = filepath.with_suffix(filepath.suffix + ".tmp")
        tmp.write_text(content, encoding=encoding)
        os.replace(str(tmp), str(filepath))
    finally:
        _release_lock(lock)


def atomic_append(filepath, content, encoding="utf-8"):
    """原子追加：锁 → 读+追加+写回 → 解锁。适合往索引文件加一行。"""
    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)
    lock_path = str(filepath) + ".lock"

    lock = _acquire_lock(lock_path)
    if not lock:
        raise TimeoutError(f"获取锁超时({LOCK_TIMEOUT}s): {filepath}")
    try:
        existing = filepath.read_text(encoding=encoding) if filepath.exists() else ""
        if existing and not existing.endswith("\n"):
            existing += "\n"
        filepath.write_text(existing + content + "\n", encoding=encoding)
    finally:
        _release_lock(lock)


def main():
    if len(sys.argv) < 4 or sys.argv[1] not in ("write", "append"):
        print("用法: python mem_lock.py write|append <目标文件> <内容文件>",
              file=sys.stderr)
        return 2
    mode, target, content_file = sys.argv[1], sys.argv[2], sys.argv[3]
    content = Path(content_file).read_text(encoding="utf-8")
    try:
        if mode == "write":
            atomic_write(target, content)
        else:
            atomic_append(target, content)
        print(f"OK: {mode} -> {target}")
        return 0
    except TimeoutError as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
