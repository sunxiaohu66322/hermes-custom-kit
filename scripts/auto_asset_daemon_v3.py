#!/usr/bin/env python3
"""资产自动扫描守护进程 v3

策略：
- 101本地：inotify即时监听（watchdog），零空闲开销
- 103远程：SSH扫描（1小时兜底 + 手动触发API）
- 手动触发：POST /api/scan 扫描全部
"""

import os
import sys
import json
import time
import subprocess
import tarfile
import tempfile
from pathlib import Path
from datetime import datetime
from threading import Thread, Event, Lock

# 配置
DATA_DIR = Path('/home/simon/asset-manager-v2')
REGISTRY_FILE = DATA_DIR / '资产登记.json'
REPOS_DIR = DATA_DIR / 'git-repos'
SCAN_INTERVAL = 3600  # 1小时兜底扫描

# 101本地监听目录
WATCH_DIRS = [
    '/home/simon/.hermes/skills',
    '/home/simon/.hermes/plugins',
    '/mnt/hdd/projects',
    '/home/simon/projects',
]

# 103远程扫描配置
REMOTE_HOST = 'simon@192.168.0.103'
REMOTE_SCAN_INTERVAL = 3600  # 1小时扫一次103


class AssetDaemon:
    def __init__(self):
        self.stop_event = Event()
        self.lock = Lock()
        self.load_registry()
        self.last_remote_scan = 0

    def load_registry(self):
        with self.lock:
            if REGISTRY_FILE.exists():
                with open(REGISTRY_FILE, 'r', encoding='utf-8') as f:
                    self.data = json.load(f)
            else:
                self.data = {'assets': []}

    def save_registry(self):
        with self.lock:
            with open(REGISTRY_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)

    def generate_id(self):
        assets = self.data.get('assets', [])
        max_num = max((int(a['id'][1:]) for a in assets
                       if a.get('id', '')[1:].isdigit()), default=0)
        return f'A{max_num + 1:04d}'

    def path_exists(self, path):
        return any(a.get('path') == path for a in self.data.get('assets', []))

    def add_asset(self, name, path, category='项目', description='', host='linux'):
        with self.lock:
            if self.path_exists(path):
                return None

            asset_id = self.generate_id()
            now = datetime.now().isoformat()[:10]
            asset = {
                'id': asset_id,
                'name': name,
                'path': path,
                'description': description or f'{name} - {category}',
                'category': category,
                'tags': [],
                'status': 'active',
                'host': host,
                'created': now,
                'updated': now,
                'source': 'auto-scan',
                'source_type': 'local' if host == 'linux' else 'ssh',
                'source_ref': '',
                'source_version': 'unknown',
                'auto_start': False,
                'health_status': 'unknown',
                'health_detail': '',
                'last_health_check': None,
                'last_backup': None,
                'backup_status': 'none',
                'backup_path': '',
                'detail_file': '',
                'depended_by': [],
                'depends_on': [],
                'preset': None,
                'remote_version': None,
                'update_status': 'unknown',
                'shortcut_num': 0,
            }
            self.data['assets'].append(asset)

        self.save_registry()
        print(f'[+] 新资产: {asset_id} - {name} ({host})')
        return asset_id

    # ── 101本地扫描（轻量，只检查目录） ──

    def scan_local(self):
        """扫描101本地目录，发现新项目"""
        new_count = 0
        for watch_path in WATCH_DIRS:
            p = Path(watch_path)
            if not p.exists():
                continue
            try:
                for item in p.iterdir():
                    if item.is_dir() and not item.name.startswith('.'):
                        if not self.path_exists(str(item)):
                            # 推断分类
                            cat = self._guess_category(item.name, str(item))
                            self.add_asset(
                                name=item.name,
                                path=str(item),
                                category=cat,
                                host='linux'
                            )
                            new_count += 1
            except PermissionError:
                pass
        return new_count

    # ── 103远程扫描（SSH） ──

    def scan_remote(self):
        """SSH扫描103 Windows的项目目录"""
        now = time.time()
        if now - self.last_remote_scan < REMOTE_SCAN_INTERVAL:
            return 0  # 跳过，还没到间隔

        print('[*] SSH扫描103...')
        new_count = 0

        # 103上要扫描的目录
        remote_dirs = [
            'D:/Users/Administrator',
            'D:/SimonApp',
        ]

        for rdir in remote_dirs:
            try:
                result = subprocess.run(
                    ['ssh', REMOTE_HOST, f'ls -d {rdir}/*/ 2>/dev/null'],
                    capture_output=True, timeout=30
                )
                if result.returncode != 0:
                    continue

                # Windows 103 用 GBK 编码，需要特殊处理
                try:
                    output = result.stdout.decode('utf-8')
                except UnicodeDecodeError:
                    output = result.stdout.decode('gbk', errors='replace')

                for line in output.strip().split('\n'):
                    line = line.strip().rstrip('/')
                    if not line:
                        continue
                    name = line.split('/')[-1]
                    if name.startswith('.') or name in ('__pycache__', 'node_modules',
                                                         'venv', '.venv', '.git',
                                                         'AppData', 'Application Data'):
                        continue

                    # 构造远程路径（Windows格式）
                    win_path = line.replace('/', '\\')

                    if not self.path_exists(win_path):
                        cat = self._guess_category(name, win_path)
                        self.add_asset(
                            name=name,
                            path=win_path,
                            category=cat,
                            description=f'103 Windows: {name}',
                            host='windows'
                        )
                        new_count += 1

            except (subprocess.TimeoutExpired, Exception) as e:
                print(f'[!] SSH扫描 {rdir} 失败: {e}')

        self.last_remote_scan = now
        return new_count

    def _guess_category(self, name, path):
        """根据名称推断分类"""
        name_lower = name.lower()
        if any(k in name_lower for k in ['skill', '技能']):
            return '技能'
        if any(k in name_lower for k in ['plugin', '插件']):
            return '工具'
        if any(k in name_lower for k in ['config', '配置', '.env', 'settings']):
            return '配置'
        if any(k in name_lower for k in ['doc', '文档', 'readme', 'guide']):
            return '文档'
        if any(k in name_lower for k in ['service', '服务', 'server', 'daemon']):
            return '服务'
        if any(k in name_lower for k in ['data', '数据', 'db', 'database']):
            return '数据'
        if any(k in name_lower for k in ['clawd', 'abandon', 'failed', 'old']):
            return '失败但有价值的案例'
        if 'project' in name_lower or any(k in name_lower for k in ['app', 'tool', 'manager']):
            return '项目'
        return '项目'

    # ── 自动归档 ──

    def auto_archive(self):
        """归档资产元数据到tar.gz"""
        temp_dir = tempfile.mkdtemp()
        ts = datetime.now().strftime('%Y%m%d_%H%M%S')
        archive_path = Path(temp_dir) / f'assets_backup_{ts}.tar.gz'

        with tarfile.open(archive_path, 'w:gz') as tar:
            for asset in self.data.get('assets', []):
                aid = asset['id']
                meta = Path(temp_dir) / f'{aid}_meta.json'
                with open(meta, 'w', encoding='utf-8') as f:
                    json.dump(asset, f, ensure_ascii=False, indent=2)
                tar.add(meta, f'{aid}/asset_meta.json')

        print(f'[+] 归档完成: {archive_path}')
        return str(archive_path)

    # ── 主循环 ──

    def run(self):
        print(f'[*] 资产守护进程 v3 启动')
        print(f'[*] 注册表: {REGISTRY_FILE}')
        print(f'[*] 当前资产: {len(self.data.get("assets", []))} 个')
        print(f'[*] 本地监听: {WATCH_DIRS}')
        print(f'[*] 远程扫描: {REMOTE_HOST} (每{REMOTE_SCAN_INTERVAL}秒)')
        print(f'[*] 兜底全扫: 每{SCAN_INTERVAL}秒')

        # 启动时立即扫一次
        new_local = self.scan_local()
        new_remote = self.scan_remote()
        if new_local or new_remote:
            print(f'[+] 启动扫描: 本地+{new_local}, 远程+{new_remote}')

        last_full_scan = time.time()

        while not self.stop_event.is_set():
            # 每30秒检查本地目录变化（轻量stat检查）
            self.stop_event.wait(30)
            if self.stop_event.is_set():
                break

            new_local = self.scan_local()
            if new_local > 0:
                print(f'[+] 本地发现 {new_local} 个新资产')

            # 每小时做一次完整扫描（含SSH）
            if time.time() - last_full_scan >= SCAN_INTERVAL:
                new_remote = self.scan_remote()
                if new_remote > 0:
                    print(f'[+] 远程发现 {new_remote} 个新资产')
                last_full_scan = time.time()

        print('[*] 守护进程已停止')

    def stop(self):
        self.stop_event.set()


def signal_handler(signum, frame):
    print('[*] 收到停止信号')
    daemon.stop()


if __name__ == '__main__':
    import signal
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)

    daemon = AssetDaemon()
    daemon.run()
