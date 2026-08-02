#!/usr/bin/env python3
"""资产扫描器 v3 - SSH cmd.exe扫描Windows + 本地Linux"""

import subprocess
from pathlib import Path
from typing import List

from .classifier import AssetClassifier

WIN_SKIP_NAMES = {"__pycache__", "node_modules", ".git", ".venv", "venv",
                   "AppData", "Application Data", "Cookies", "GPUCache",
                   "NetHood", "PrintHood", "Recent", "SendTo", "Templates",
                   "Favorites", "Links", "Searches", "Contacts",
                   "缓存", "lock", "settings", "sys", "data"}

LINUX_SKIP = {
    ".cache", ".local", ".npm", ".config", ".ssh", "node_modules", "__pycache__",
    ".git", ".venv", "venv", "backup", "cache", "log", "logs", "tmp", "temp",
    ".cargo", ".rustup", ".nvm", ".pyenv",
}

REMOTE_WIN_HOST = "Administrator@192.168.0.103"
REMOTE_WIN_DIRS = [
    ("D:\\Users\\Administrator", "D:/Users/Administrator"),
    ("D:\\SimonApp", "D:/SimonApp"),
]


class AssetScanner:
    def __init__(self, existing_paths: set, existing_names: set):
        self.existing_paths = existing_paths
        self.existing_names = existing_names

    def scan_windows(self, **kwargs) -> List[dict]:
        """SSH到103用cmd.exe /c dir扫描"""
        unregistered = []
        for win_dir, unix_prefix in REMOTE_WIN_DIRS:
            output, rc = self._ssh_cmd(
                REMOTE_WIN_HOST,
                f'cmd.exe /c dir "{win_dir}" /b /ad 2>nul',
                timeout=30
            )
            if rc != 0 or not output:
                continue
            for name in output.split("\n"):
                name = name.strip()
                if not name or name in WIN_SKIP_NAMES or name.startswith("."):
                    continue
                win_path = f"{unix_prefix}/{name}"
                if win_path in self.existing_paths or name in self.existing_names:
                    continue
                category = "项目"
                unregistered.append({
                    "name": name,
                    "path": win_path,
                    "category": category,
                    "status": "active",
                    "is_dir": True,
                    "source": "scan",
                    "host": "windows",
                    "description": f"103 Windows: {name}",
                })
        return unregistered

    def scan_linux(self, scan_paths=None, **kwargs) -> List[dict]:
        if scan_paths is None:
            scan_paths = ["/home/simon/"]
        unregistered = []
        for scan_path in scan_paths:
            p = Path(scan_path)
            if not p.exists():
                continue
            try:
                for item in p.iterdir():
                    if item.is_dir() and not item.name.startswith("."):
                        if item.name not in LINUX_SKIP:
                            if str(item) not in self.existing_paths and item.name not in self.existing_names:
                                unregistered.append({
                                    "name": item.name,
                                    "path": str(item),
                                    "category": "项目",
                                    "status": "active",
                                    "is_dir": True,
                                    "source": "scan",
                                    "host": "linux",
                                })
            except PermissionError:
                pass
        return unregistered

    @staticmethod
    def _ssh_cmd(host: str, cmd: str, timeout: int = 15) -> tuple:
        try:
            result = subprocess.run(
                ["ssh", "-o", "ConnectTimeout=5", "-o", "StrictHostKeyChecking=no", host, cmd],
                capture_output=True, timeout=timeout,
            )
            try:
                output = result.stdout.decode("utf-8")
            except UnicodeDecodeError:
                output = result.stdout.decode("gbk", errors="replace")
            return output.strip(), result.returncode
        except (subprocess.TimeoutExpired, Exception) as e:
            return str(e), -1
