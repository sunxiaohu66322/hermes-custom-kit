"""
记忆系统快照脚本

功能：对六智能体共治记忆系统做完整快照备份。
用途：在每一步改动前自动备份，出问题时可回滚。

使用方法：
    python snapshot.py --step step0_before      # 创建快照
    python snapshot.py --step step1_gc           # 创建快照
    python snapshot.py --list                     # 列出所有快照
    python snapshot.py --step xxx --no-clean      # 创建快照但不清理旧快照
"""
import argparse
import hashlib
import json
import logging
import shutil
import sys
from datetime import datetime, timedelta
from pathlib import Path

# === 路径常量（跨平台自适应）===
try:
    from paths import HERMES_ROOT, MEMORIES_DIR, MEMOS_DB, FACTS_JSON
except ImportError:
    HERMES_ROOT = Path(r"/home/simon/.hermes")
    MEMORIES_DIR = HERMES_ROOT / "memories"
    MEMOS_DB = HERMES_ROOT / "memos-plugin" / "data" / "memos.db"
    FACTS_JSON = HERMES_ROOT / "phoenix" / "data" / "memory" / "facts.json"
# 根目录下的可选文件（不存在则跳过，不报错）
ROOT_FILES = ["MEMORY.md", "USER.md", "SOUL.md", "AGENTS.md"]
# INDEX.md 单独再拷一份（虽然已在 memories 目录里，任务要求单独保留一份方便查看）
INDEX_FILE = MEMORIES_DIR / "INDEX.md"

SNAPSHOTS_ROOT = HERMES_ROOT / "snapshots"
SCRIPTS_DIR = HERMES_ROOT / "scripts" / "memory"
LOG_FILE = SCRIPTS_DIR / "snapshot.log"

# 旧快照保留天数
RETENTION_DAYS = 30
# 算 sha256 时分块大小（避免大文件一次性读入内存）
CHUNK_SIZE = 1024 * 1024  # 1MB


def setup_logger() -> logging.Logger:
    """配置日志：同时输出到 stdout 和 snapshot.log 文件。"""
    SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("snapshot")
    logger.setLevel(logging.INFO)
    # 避免重复添加 handler（多次调用时）
    if logger.handlers:
        return logger
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    # 控制台输出
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    # 文件输出（追加模式，UTF-8）
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    return logger


def compute_sha256(file_path: Path) -> str:
    """计算文件 sha256，分块读取避免内存爆掉。返回 'sha256:xxxx' 格式。"""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(CHUNK_SIZE)
            if not chunk:
                break
            hasher.update(chunk)
    return f"sha256:{hasher.hexdigest()}"


def format_size(size_bytes: int) -> str:
    """字节数转人话，比如 121303040 -> '115.6 MB'。"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def create_snapshot(step_name: str, logger: logging.Logger) -> Path:
    """创建快照。返回快照目录路径。"""
    # 1. 校验关键源文件存在
    if not MEMORIES_DIR.exists():
        raise FileNotFoundError(f"记忆目录不存在: {MEMORIES_DIR}")
    if not MEMOS_DB.exists():
        raise FileNotFoundError(f"memos.db 不存在: {MEMOS_DB}")
    if not FACTS_JSON.exists():
        raise FileNotFoundError(f"facts.json 不存在: {FACTS_JSON}")

    # 2. 生成快照目录名：YYYYMMDD_HHMMSS_<step_name>
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    # step_name 里可能有非法字符，只保留字母数字下划线和连字符
    safe_step = "".join(c if c.isalnum() or c in "_-" else "_" for c in step_name)
    snapshot_name = f"{timestamp}_{safe_step}"
    snapshot_dir = SNAPSHOTS_ROOT / snapshot_name

    if snapshot_dir.exists():
        raise FileExistsError(f"快照目录已存在（同秒重复创建？）: {snapshot_dir}")

    snapshot_dir.mkdir(parents=True)
    logger.info(f"开始创建快照: {snapshot_name}")
    logger.info(f"快照目录: {snapshot_dir}")

    file_count = 0
    total_size = 0

    try:
        # 3. 复制 memories 整个目录（所有 .md 胶囊文件）
        dest_memories = snapshot_dir / "memories"
        logger.info(f"复制 memories 目录: {MEMORIES_DIR} -> {dest_memories}")
        shutil.copytree(MEMORIES_DIR, dest_memories)
        for f in dest_memories.rglob("*"):
            if f.is_file():
                file_count += 1
                total_size += f.stat().st_size
        logger.info(f"memories 目录复制完成: {file_count} 个文件")

        # 4. 复制 memos.db（大文件，用 shutil.copy2 不读内容到内存，保留元数据）
        dest_memos = snapshot_dir / "memos.db"
        logger.info(f"复制 memos.db ({format_size(MEMOS_DB.stat().st_size)})...")
        shutil.copy2(MEMOS_DB, dest_memos)
        file_count += 1
        total_size += dest_memos.stat().st_size
        logger.info("memos.db 复制完成")

        # 5. 复制 facts.json
        dest_facts = snapshot_dir / "facts.json"
        logger.info("复制 facts.json...")
        shutil.copy2(FACTS_JSON, dest_facts)
        file_count += 1
        total_size += dest_facts.stat().st_size
        logger.info("facts.json 复制完成")

        # 6. 复制根目录下的可选文件（不存在则跳过，不报错）
        for root_file_name in ROOT_FILES:
            src = HERMES_ROOT / root_file_name
            if src.exists() and src.is_file():
                dest = snapshot_dir / root_file_name
                logger.info(f"复制 {root_file_name}...")
                shutil.copy2(src, dest)
                file_count += 1
                total_size += dest.stat().st_size
            else:
                logger.info(f"跳过 {root_file_name}（根目录不存在）")

        # 7. INDEX.md 单独再拷一份（任务要求，方便单独查看，虽然已在 memories 目录里）
        if INDEX_FILE.exists():
            dest_index = snapshot_dir / "INDEX.md"
            shutil.copy2(INDEX_FILE, dest_index)
            logger.info("INDEX.md 单独拷贝完成")

        # 8. 计算 checksums（memos.db + facts.json，这两个最关键）
        logger.info("计算校验和 (sha256)...")
        checksums = {
            "memos.db": compute_sha256(dest_memos),
            "facts.json": compute_sha256(dest_facts),
        }

        # 9. 写 snapshot_meta.json（快照元信息）
        meta = {
            "created_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
            "step_name": step_name,
            "snapshot_name": snapshot_name,
            "file_count": file_count,
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "checksums": checksums,
            "expire_at": (datetime.now() + timedelta(days=RETENTION_DAYS)).strftime("%Y-%m-%d"),
            "sources": {
                "memories_dir": str(MEMORIES_DIR),
                "memos_db": str(MEMOS_DB),
                "facts_json": str(FACTS_JSON),
                "root_files_present": [f for f in ROOT_FILES if (HERMES_ROOT / f).exists()],
            },
        }
        meta_file = snapshot_dir / "snapshot_meta.json"
        with open(meta_file, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
        logger.info(f"元信息已写入: {meta_file}")

        logger.info("快照创建成功！")
        logger.info(f"  文件数: {file_count}")
        logger.info(f"  总大小: {format_size(total_size)}")
        logger.info(f"  memos.db sha256: {checksums['memos.db']}")
        logger.info(f"  facts.json sha256: {checksums['facts.json']}")

        return snapshot_dir

    except Exception as e:
        # 出错时清理半成品快照目录，避免留下残缺数据误导后续
        logger.error(f"快照创建失败: {e}")
        logger.error(f"清理半成品快照目录: {snapshot_dir}")
        if snapshot_dir.exists():
            shutil.rmtree(snapshot_dir, ignore_errors=True)
        raise


def list_snapshots(logger: logging.Logger) -> list:
    """列出所有快照。返回按时间排序（新->旧）的快照信息列表。"""
    if not SNAPSHOTS_ROOT.exists():
        logger.info("暂无快照（snapshots 目录不存在）")
        return []

    snapshots = []
    for d in SNAPSHOTS_ROOT.iterdir():
        if not d.is_dir():
            continue
        meta_file = d / "snapshot_meta.json"
        if meta_file.exists():
            try:
                with open(meta_file, "r", encoding="utf-8") as f:
                    meta = json.load(f)
                snapshots.append({
                    "name": d.name,
                    "created_at": meta.get("created_at", "未知"),
                    "step_name": meta.get("step_name", "未知"),
                    "file_count": meta.get("file_count", 0),
                    "total_size_mb": meta.get("total_size_mb", 0),
                })
            except Exception as e:
                logger.warning(f"读取 {d.name} 的 meta 失败: {e}")
                snapshots.append({
                    "name": d.name,
                    "created_at": "meta损坏",
                    "step_name": "未知",
                    "file_count": 0,
                    "total_size_mb": 0,
                })
        else:
            snapshots.append({
                "name": d.name,
                "created_at": "无meta",
                "step_name": "未知",
                "file_count": 0,
                "total_size_mb": 0,
            })

    # 按名字（含时间戳）排序，新的在前
    snapshots.sort(key=lambda x: x["name"], reverse=True)
    return snapshots


def clean_old_snapshots(logger: logging.Logger) -> int:
    """清理超过 30 天的旧快照。返回清理数量。"""
    if not SNAPSHOTS_ROOT.exists():
        return 0

    cutoff = datetime.now() - timedelta(days=RETENTION_DAYS)
    cleaned = 0

    for d in SNAPSHOTS_ROOT.iterdir():
        if not d.is_dir():
            continue
        # 优先看 meta 里的 expire_at，其次看目录修改时间
        meta_file = d / "snapshot_meta.json"
        should_clean = False
        if meta_file.exists():
            try:
                with open(meta_file, "r", encoding="utf-8") as f:
                    meta = json.load(f)
                expire_str = meta.get("expire_at")
                if expire_str:
                    expire_date = datetime.strptime(expire_str, "%Y-%m-%d")
                    if datetime.now() > expire_date:
                        should_clean = True
            except Exception:
                # meta 损坏，用目录修改时间兜底判断
                if datetime.fromtimestamp(d.stat().st_mtime) < cutoff:
                    should_clean = True
        else:
            if datetime.fromtimestamp(d.stat().st_mtime) < cutoff:
                should_clean = True

        if should_clean:
            logger.info(f"清理过期快照: {d.name}")
            shutil.rmtree(d, ignore_errors=True)
            cleaned += 1

    return cleaned


def main():
    parser = argparse.ArgumentParser(
        description="记忆系统快照工具 - 备份六智能体共治记忆系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  python snapshot.py --step step0_before      # 改动前快照
  python snapshot.py --step step1_gc           # GC 前快照
  python snapshot.py --list                     # 列出所有快照
  python snapshot.py --step xxx --no-clean      # 创建快照但跳过清理
        """,
    )
    parser.add_argument(
        "--step",
        type=str,
        help="快照步骤名（如 step0_before、step1_gc）",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="列出所有快照",
    )
    parser.add_argument(
        "--no-clean",
        action="store_true",
        help="跳过旧快照清理（默认会清理 30 天前的）",
    )

    args = parser.parse_args()
    logger = setup_logger()

    try:
        if args.list:
            snapshots = list_snapshots(logger)
            if not snapshots:
                print("暂无快照")
            else:
                print(f"\n{'='*80}")
                print(f"快照列表（共 {len(snapshots)} 个，新->旧）")
                print(f"{'='*80}")
                print(f"{'快照名':<40} {'创建时间':<22} {'步骤':<18} {'文件数':<8} {'大小(MB)'}")
                print(f"{'-'*40} {'-'*22} {'-'*18} {'-'*8} {'-'*10}")
                for s in snapshots:
                    print(f"{s['name']:<40} {s['created_at']:<22} {str(s['step_name']):<18} {s['file_count']:<8} {s['total_size_mb']}")
                print(f"{'='*80}\n")
            return 0

        if not args.step:
            parser.error("--step 参数是必须的（除非用 --list）")

        # 创建快照
        snapshot_dir = create_snapshot(args.step, logger)

        # 清理旧快照（默认开启）
        if not args.no_clean:
            cleaned = clean_old_snapshots(logger)
            if cleaned > 0:
                logger.info(f"已清理 {cleaned} 个过期快照")

        return 0

    except Exception as e:
        logger.error(f"快照操作失败: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
