#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
迅雷下载调用工具

用途：
    遇到大型文件（几个G的模型、数据集等）时，调用本机迅雷 GUI 下载，
    而不是用 curl/wget 命令栏下载（慢、易断、无多线程加速）。

调用方式：
    # Windows 端 Python（推荐，迅雷是 Windows 程序）
    python thunder_download.py <URL> [--name <文件名>] [--dir <下载目录>]

    # WSL 端调用（会自动转 Windows 路径）
    python3 thunder_download.py <URL> [--name <文件名>] [--dir <下载目录>]

原理：
    迅雷11的 Thunder.exe 接受 URL 作为命令行参数，启动 GUI 并自动添加下载任务。
    Thunder.exe 是 GUI 程序，调用后立即返回，不等下载完成。
    迅雷11 移除了 COM 接口（ThunderEng.UrlDownloadToFile），
    所以无法脚本化控制文件名/路径/监控进度——这些需在 GUI 里确认。

注意：
    - 迅雷必须已安装且能正常启动
    - URL 必须是直链或迅雷支持的协议（http/https/ftp/ed2k/thunder/磁力链）
    - 文件名会按 URL 自动推断（如 ModelScope 的 /repo 路径会被命名为 "repo"，
      需要手动在 GUI 里改名，或下载后用 mv 重命名）
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

# 迅雷 Thunder.exe 默认安装路径候选（Windows 原生路径）
THUNDER_CANDIDATES_WIN = [
    # 103 工作站实际位置（黑域基地版）
    r"E:\Program Files (x86)\[Windows] 迅雷v11.1.12.1692 不限速最终版 [Hybase.com]黑域基地\[Windows] 迅雷v11.1.12.1692 不限速最终版 [Hybase.com]黑域基地\Thunder\Program\Thunder.exe",
    # 标准安装路径
    r"C:\Program Files (x86)\Thunder Network\Thunder\Program\Thunder.exe",
    r"C:\Program Files\Thunder Network\Thunder\Program\Thunder.exe",
    r"D:\Program Files\Thunder Network\Thunder\Program\Thunder.exe",
    r"D:\Thunder Network\Thunder\Program\Thunder.exe",
    r"E:\Program Files\Thunder Network\Thunder\Program\Thunder.exe",
    r"E:\Thunder Network\Thunder\Program\Thunder.exe",
    # 迅雷X
    r"C:\Program Files (x86)\ThunderX\Program\Thunder.exe",
]


def _is_wsl() -> bool:
    """检测是否在 WSL 环境运行。"""
    return sys.platform == "linux" and os.path.exists("/proc/sys/fs/binfmt_misc/WSLInterop")


def _win_to_wsl_path(win_path: str) -> str:
    """Windows 路径转 WSL 路径（用于 WSL 端检测文件存在性）。"""
    if not win_path or len(win_path) < 2 or win_path[1] != ":":
        return win_path
    drive = win_path[0].lower()
    rest = win_path[2:].replace("\\", "/")
    return f"/mnt/{drive}{rest}"


def find_thunder() -> tuple[str | None, bool]:
    """查找 Thunder.exe 路径。

    Returns:
        (path, is_windows_native):
            path: 找到的路径（Windows 原生格式或 WSL 格式）
            is_windows_native: True=Windows 原生 Python，False=WSL Python
    """
    is_wsl = _is_wsl()

    for win_path in THUNDER_CANDIDATES_WIN:
        if is_wsl:
            # WSL 端：转成 /mnt/x/... 检测
            wsl_path = _win_to_wsl_path(win_path)
            if os.path.isfile(wsl_path):
                return win_path, False  # 返回 Windows 原生路径（给 subprocess 用）
        else:
            # Windows 原生 Python
            if os.path.isfile(win_path):
                return win_path, True

    # 兜底：PATH 里找
    found = shutil.which("Thunder") or shutil.which("thunder")
    if found:
        return found, not is_wsl

    return None, not is_wsl


def download_with_thunder(
    url: str,
    filename: str | None = None,
    download_dir: str | None = None,
    wait: bool = False,
) -> int:
    """用迅雷 GUI 下载文件。

    Args:
        url: 下载地址
        filename: 期望的文件名（迅雷 GUI 可能不遵守，需手动确认）
        download_dir: 期望的下载目录（同上）
        wait: True=阻塞等待迅雷进程退出；False=启动后立即返回

    Returns:
        Thunder.exe 进程退出码（wait=False 时为 0 表示启动成功）
    """
    thunder_path, is_windows_native = find_thunder()
    if not thunder_path:
        print("[ERROR] 未找到 Thunder.exe，请确认迅雷已安装", file=sys.stderr)
        print("[ERROR] 候选路径均不存在，可手动指定：", file=sys.stderr)
        for p in THUNDER_CANDIDATES_WIN:
            print(f"         - {p}", file=sys.stderr)
        return 1

    print(f"[INFO] 迅雷路径: {thunder_path}")
    print(f"[INFO] 下载 URL: {url}")
    if filename:
        print(f"[INFO] 期望文件名: {filename}（需在迅雷 GUI 里确认）")
    if download_dir:
        print(f"[INFO] 期望下载目录: {download_dir}（需在迅雷 GUI 里确认）")

    # 迅雷11命令行调用：Thunder.exe <URL>
    # 支持的协议：http/https/ftp/ed2k/thunder/磁力链
    cmd = [thunder_path, url]

    try:
        if is_windows_native:
            # Windows 原生 Python：直接启动
            DETACHED_PROCESS = 0x00000008
            CREATE_NEW_PROCESS_GROUP = 0x00000200
            proc = subprocess.Popen(
                cmd,
                creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP,
                close_fds=True,
            )
        else:
            # WSL Python：需要通过 cmd.exe /c 启动 Windows 程序
            # 用 start 命令让它独立运行
            win_path = thunder_path
            # cmd.exe /c start "" "Thunder.exe 路径" "URL"
            cmd_str = f'start "" "{win_path}" "{url}"'
            proc = subprocess.Popen(
                ["cmd.exe", "/c", cmd_str],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
            )

        print(f"[OK] 迅雷已启动，PID={proc.pid}")
        print("[提示] 请在弹出的迅雷窗口里确认文件名和下载目录")

        if wait:
            print("[INFO] 等待迅雷进程退出...")
            ret = proc.wait()
            print(f"[INFO] 迅雷退出码: {ret}")
            return ret
        return 0

    except Exception as e:
        print(f"[ERROR] 启动迅雷失败: {e}", file=sys.stderr)
        return 2


def main():
    parser = argparse.ArgumentParser(
        description="用迅雷 GUI 下载大文件（替代 curl/wget）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 下载 ModelScope 上的 GGUF 模型
  python thunder_download.py "https://modelscope.cn/api/v1/models/Qwen/Qwen3-4B-GGUF/repo?Revision=master&FilePath=Qwen3-4B-Q4_K_M.gguf" --name Qwen3-4B-Q4_K_M.gguf

  # 下载 HuggingFace 模型
  python thunder_download.py "https://huggingface.co/Qwen/Qwen3-4B/resolve/main/model.gguf"

  # 磁力链
  python thunder_download.py "magnet:?xt=urn:btih:abcdef123456"
        """,
    )
    parser.add_argument("url", help="下载地址（http/https/ftp/ed2k/磁力链）")
    parser.add_argument("--name", help="期望的文件名（需在迅雷 GUI 里确认）")
    parser.add_argument("--dir", help="期望的下载目录（需在迅雷 GUI 里确认）")
    parser.add_argument("--wait", action="store_true", help="阻塞等待迅雷退出")

    args = parser.parse_args()

    ret = download_with_thunder(
        url=args.url,
        filename=args.name,
        download_dir=args.dir,
        wait=args.wait,
    )
    sys.exit(ret)


if __name__ == "__main__":
    main()
