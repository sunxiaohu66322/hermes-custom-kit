"""paths.py — 跨平台路径自适应模块

在 WSL 侧:     /home/simon/.hermes (原生, 2026-07-29迁移)
在 Windows 侧: /home/simon/.hermes (旧, 仅fallback)
自动检测,统一暴露 HERMES_ROOT 等路径常量。
"""
import os
import sys
from pathlib import Path

def _resolve_hermes_root() -> Path:
    """自动检测 .hermes 根目录"""
    # 1. 环境变量覆盖
    env = os.environ.get("HERMES_ROOT")
    if env and Path(env).exists():
        return Path(env)
    # 2. 按平台选择候选路径
    if sys.platform == "win32":
        candidates = [Path(r"/home/simon/.hermes")]
    else:
        # 2026-07-29 迁移: WSL原生路径优先
        candidates = [
            Path("/home/simon/.hermes"),       # WSL原生(已迁移)
            Path("/home/simon/.hermes"),             # I盘fallback
        ]
    for c in candidates:
        if c.exists():
            return c
    # 3. 相对于本文件向上找
    p = Path(__file__).resolve().parent  # scripts/memory/
    for _ in range(5):
        if (p / "memories").is_dir():
            return p
        p = p.parent
    # 4. fallback: 返回第一个候选(让错误信息有意义)
    return candidates[0] if candidates else Path("/home/simon/.hermes")

HERMES_ROOT = _resolve_hermes_root()
MEMORIES_DIR = HERMES_ROOT / "memories"
MEMOS_DB = HERMES_ROOT / "memos-plugin" / "data" / "memos.db"
FACTS_JSON = HERMES_ROOT / "phoenix" / "data" / "memory" / "facts.json"
INDEX_FILE = MEMORIES_DIR / "INDEX.md"
MEMORY_FILE = MEMORIES_DIR / "MEMORY.md"
USER_FILE = MEMORIES_DIR / "USER.md"
SHARED_RULES = MEMORIES_DIR / "shared_rules.md"
SCRIPTS_DIR = HERMES_ROOT / "scripts" / "memory"
SNAPSHOTS_ROOT = HERMES_ROOT / "snapshots"
TRASH_DIR = MEMORIES_DIR / "trash"
PENDING_DIR = MEMORIES_DIR / "pending"
DAILY_DIR = MEMORIES_DIR / "daily"
ARCHIVE_FILE = MEMORIES_DIR / "shared-session-archive.md"
INDEX_LOCK = MEMORIES_DIR / "INDEX.lock"
ROOT_FILES = [MEMORY_FILE, USER_FILE, SHARED_RULES, INDEX_FILE]

if __name__ == "__main__":
    print(f"HERMES_ROOT  = {HERMES_ROOT}")
    print(f"MEMORIES_DIR = {MEMORIES_DIR}")
    print(f"exists       = {HERMES_ROOT.exists()}")
