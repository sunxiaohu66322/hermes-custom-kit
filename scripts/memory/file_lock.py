"""跨进程文件锁(Windows + Linux 兼容)

用途:保护 6 个 AI 智能体并发修改 I:\\.hermes\\memories\\INDEX.md 时不丢行。
现有 mem_lock.py 的 atomic_write 只保证单次写入原子,不保护"读-改-写"事务。
本模块提供 FileLock 类,在整个"读 INDEX.md → 修改 → 写回"过程加全局锁。

实现:
- Windows: msvcrt.locking()(标准库)
- Linux:   fcntl.flock()(标准库)
- 锁文件路径:I:\\.hermes\\memories\\INDEX.lock(锁文件本身,不是被锁的文件)
- 进程崩溃时锁自动释放(OS 级保证,fd 关闭即释放)

用法:
    from file_lock import with_index_lock
    with with_index_lock():
        # 在这里读-改-写 INDEX.md,保证不会被其他进程打断
        content = INDEX_PATH.read_text(encoding="utf-8")
        content += new_line + "\\n"
        INDEX_PATH.write_text(content, encoding="utf-8")
"""
from __future__ import annotations

from paths import INDEX_LOCK as _IL

import errno
import os
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Optional


class LockTimeoutError(Exception):
    """获取文件锁超时"""

    def __init__(self, lock_path: Path, timeout: float):
        self.lock_path = lock_path
        self.timeout = timeout
        super().__init__(
            f"获取锁超时: {lock_path} (等待 {timeout:.1f}s)"
        )


class FileLock:
    """跨进程文件锁(Windows + Linux 兼容)

    用法:
        with FileLock(Path(r"I:\\.hermes\\memories\\INDEX.lock")) as lock:
            # 在这里读-改-写 INDEX.md,保证不会被其他进程打断
            ...
    """

    def __init__(
        self,
        lock_path: Path,
        timeout: float = 10.0,
        poll_interval: float = 0.05,
    ):
        """
        参数:
            lock_path:     锁文件路径(锁文件本身,不是被锁的文件)
            timeout:       获取锁超时秒数,超时 raise LockTimeoutError
            poll_interval: 抢锁失败后轮询间隔秒数
        """
        self.lock_path = Path(lock_path)
        self.timeout = float(timeout)
        self.poll_interval = float(poll_interval)
        self._fd: Optional[int] = None
        self._acquired = False

    # ---- 上下文管理协议 ----
    def __enter__(self) -> "FileLock":
        self.acquire()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.release()
        # 不吞异常,返回 None/False 让异常继续传播
        return False

    # ---- 显式 acquire / release ----
    def acquire(self) -> None:
        """阻塞获取锁,超时 raise LockTimeoutError"""
        # 确保父目录存在
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)

        deadline = time.monotonic() + self.timeout
        while True:
            # 打开(或创建)锁文件
            # O_RDWR: 读写模式; O_CREAT: 不存在则创建; 0o644: 权限
            fd = os.open(str(self.lock_path), os.O_RDWR | os.O_CREAT, 0o644)
            try:
                if self._try_lock(fd):
                    self._fd = fd
                    self._acquired = True
                    return
            except OSError:
                # 非预期错误:关闭 fd 后向上抛
                os.close(fd)
                raise
            # 锁被占用:关闭 fd,等一会儿再试
            os.close(fd)
            if time.monotonic() >= deadline:
                raise LockTimeoutError(self.lock_path, self.timeout)
            time.sleep(self.poll_interval)

    def release(self) -> None:
        """释放锁并删除锁文件"""
        if not self._acquired:
            return
        try:
            self._try_unlock(self._fd)
        finally:
            try:
                os.close(self._fd)
            except OSError:
                pass
            self._fd = None
            self._acquired = False
            # 删除锁文件(忽略错误,可能已被其他进程打开)
            try:
                self.lock_path.unlink()
            except OSError:
                pass

    # ---- 平台相关内部实现 ----
    def _try_lock(self, fd: int) -> bool:
        """尝试加锁,成功返回 True,锁被占用返回 False,其他错误向上抛

        Windows: msvcrt.locking 锁的是从当前文件位置开始的 N 字节
        Linux:   fcntl.flock 锁整个文件,与位置无关
        统一 seek 到 0,保证 Windows 行为确定
        """
        os.lseek(fd, 0, os.SEEK_SET)
        if sys.platform == "win32":
            import msvcrt
            try:
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                return True
            except OSError as e:
                # EACCES=锁被占, EDEADLOCK=死锁
                if e.errno in (errno.EACCES, errno.EDEADLOCK):
                    return False
                raise
        else:
            import fcntl
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return True
            except OSError as e:
                # EAGAIN/EACCES=锁被占
                if e.errno in (errno.EAGAIN, errno.EACCES):
                    return False
                raise

    def _try_unlock(self, fd: int) -> None:
        """释放锁(忽略错误,fd 关闭时 OS 也会自动释放)"""
        if sys.platform == "win32":
            import msvcrt
            try:
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
        else:
            # Linux: close fd 即自动释放,无需显式 LOCK_UN
            pass


# ---- 便捷函数 ----
@contextmanager
def with_index_lock(timeout: float = 10.0):
    """专门给 INDEX.md 用的锁上下文管理器

    用法:
        with with_index_lock():
            # 读-改-写 INDEX.md
            ...
    """
    lock = FileLock(Path(r"/home/simon/.hermes\memories\INDEX.lock"), timeout)
    with lock:
        yield lock


# ---- 自测入口 ----
def _worker_append(worker_id: int, lock_path: str, data_path: str, n_lines: int) -> int:
    """子进程 worker:加锁后循环 n_lines 次,每次读-追加-写一行

    模拟真实场景:6 个 AI 并发往 INDEX.md 追加索引行。
    每次"读-改-写"都在锁保护下进行,保证不丢行。
    """
    lock = FileLock(Path(lock_path), timeout=30.0)
    lines_written = 0
    for i in range(n_lines):
        with lock:
            # 读现有内容
            try:
                content = Path(data_path).read_text(encoding="utf-8")
            except FileNotFoundError:
                content = ""
            # 追加一行
            line = f"worker{worker_id}-line{i}\n"
            Path(data_path).write_text(content + line, encoding="utf-8")
            lines_written += 1
    return lines_written


def _self_test_concurrent() -> int:
    """2 子进程并发追加,验证不丢行

    使用临时文件模拟,不碰真实 INDEX.md。
    """
    import multiprocessing as mp
    import tempfile

    tmp_dir = Path(tempfile.gettempdir())
    lock_path = tmp_dir / "_hermes_file_lock_concurrent.lock"
    data_path = tmp_dir / "_hermes_file_lock_concurrent.txt"

    # 清理可能残留
    for f in (lock_path, data_path):
        try:
            f.unlink()
        except OSError:
            pass
    # 创建空数据文件
    data_path.write_text("", encoding="utf-8")

    N_PER_WORKER = 10
    expected = 2 * N_PER_WORKER
    print(f"[并发自测] 2 个子进程,各追加 {N_PER_WORKER} 行,期望 {expected} 行")
    print(f"[并发自测] 锁文件: {lock_path}")
    print(f"[并发自测] 数据文件: {data_path}")
    print(f"[并发自测] 启动子进程...")

    # Windows multiprocessing 用 spawn,worker 函数必须可 pickle(模块级函数 OK)
    ctx = mp.get_context("spawn")
    p1 = ctx.Process(
        target=_worker_append,
        args=(1, str(lock_path), str(data_path), N_PER_WORKER),
    )
    p2 = ctx.Process(
        target=_worker_append,
        args=(2, str(lock_path), str(data_path), N_PER_WORKER),
    )

    p1.start()
    p2.start()
    # 60 秒超时(正常应几秒内完成)
    p1.join(timeout=60)
    p2.join(timeout=60)

    if p1.exitcode != 0 or p2.exitcode != 0:
        print(
            f"[并发自测] 失败: p1.exitcode={p1.exitcode}, "
            f"p2.exitcode={p2.exitcode}"
        )
        # 强制清理可能残留的子进程
        if p1.is_alive():
            p1.terminate()
        if p2.is_alive():
            p2.terminate()
        return 1

    # 验证行数
    content = data_path.read_text(encoding="utf-8")
    lines = [l for l in content.splitlines() if l.strip()]
    if len(lines) != expected:
        print(
            f"[并发自测] 失败: 期望 {expected} 行,实际 {len(lines)} 行(丢行!)"
        )
        for i, l in enumerate(lines):
            print(f"  {i + 1}: {l}")
        return 1

    # 验证每行格式正确
    valid = all(l.startswith(("worker1-line", "worker2-line")) for l in lines)
    if not valid:
        print("[并发自测] 失败: 存在格式错误的行")
        for l in lines:
            print(f"  {l}")
        return 1

    # 验证两个 worker 各写了 N 行
    w1_count = sum(1 for l in lines if l.startswith("worker1-line"))
    w2_count = sum(1 for l in lines if l.startswith("worker2-line"))
    if w1_count != N_PER_WORKER or w2_count != N_PER_WORKER:
        print(
            f"[并发自测] 失败: worker1={w1_count}行, worker2={w2_count}行 "
            f"(各应为 {N_PER_WORKER} 行)"
        )
        return 1

    print(
        f"[并发自测] 成功: 共 {len(lines)} 行全部写入 "
        f"(worker1={w1_count}, worker2={w2_count}),无丢行 ✓"
    )

    # 清理
    for f in (lock_path, data_path):
        try:
            f.unlink()
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    print("=" * 60)
    print("file_lock.py 自测(2 子进程并发追加,验证不丢行)")
    print("=" * 60)
    rc = _self_test_concurrent()
    if rc == 0:
        print("\n[结论] 自测通过 ✓")
    else:
        print("\n[结论] 自测失败 ✗")
    sys.exit(rc)
