"""
记忆系统回滚脚本

功能：从指定快照回滚记忆系统。
设计：幂等 - 回滚前先自动做一次 before_rollback 快照，防止回滚出错无法再回滚。

使用方法：
    python rollback.py --snapshot 20260627_220000_step0_before   # 用指定快照回滚
    python rollback.py --snapshot latest                            # 用最新快照回滚
    python rollback.py --list                                        # 列出可回滚的快照

注意：
  - 回滚前会自动创建 before_rollback 安全快照
  - memos.db 被占用时会失败，请先停止 Memos 服务
  - 回滚后原快照保留，可再次回滚
"""
import argparse
import hashlib
import json
import logging
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

# === 路径常量（与 snapshot.py 保持一致）===
HERMES_ROOT = Path(r"/home/simon/.hermes")
MEMORIES_DIR = HERMES_ROOT / "memories"
MEMOS_DB = HERMES_ROOT / "memos-plugin" / "data" / "memos.db"
FACTS_JSON = HERMES_ROOT / "phoenix" / "data" / "memory" / "facts.json"
ROOT_FILES = ["MEMORY.md", "USER.md", "SOUL.md", "AGENTS.md"]

SNAPSHOTS_ROOT = HERMES_ROOT / "snapshots"
SCRIPTS_DIR = HERMES_ROOT / "scripts" / "memory"
LOG_FILE = SCRIPTS_DIR / "rollback.log"
SNAPSHOT_SCRIPT = SCRIPTS_DIR / "snapshot.py"

CHUNK_SIZE = 1024 * 1024  # 1MB，算 sha256 分块大小


def setup_logger() -> logging.Logger:
    """配置日志：同时输出到 stdout 和 rollback.log 文件。"""
    SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("rollback")
    logger.setLevel(logging.INFO)
    if logger.handlers:
        return logger
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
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
    """字节数转人话。"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def find_snapshot(name: str, logger: logging.Logger) -> Path:
    """根据名称查找快照目录。支持 'latest' 关键字自动取最新。"""
    if not SNAPSHOTS_ROOT.exists():
        raise FileNotFoundError(f"快照根目录不存在: {SNAPSHOTS_ROOT}")

    if name == "latest":
        # 找最新的带 meta 的快照
        candidates = []
        for d in SNAPSHOTS_ROOT.iterdir():
            if d.is_dir() and (d / "snapshot_meta.json").exists():
                candidates.append(d)
        if not candidates:
            raise FileNotFoundError("没有任何带 meta 的快照可回滚")
        # 按名字（含时间戳）排序，取最新
        candidates.sort(key=lambda x: x.name, reverse=True)
        logger.info(f"使用最新快照: {candidates[0].name}")
        return candidates[0]

    snapshot_dir = SNAPSHOTS_ROOT / name
    if not snapshot_dir.exists():
        raise FileNotFoundError(f"快照不存在: {snapshot_dir}")
    if not (snapshot_dir / "snapshot_meta.json").exists():
        raise FileNotFoundError(f"快照 meta 不存在，无法回滚: {snapshot_dir / 'snapshot_meta.json'}")
    return snapshot_dir


def create_pre_rollback_snapshot(logger: logging.Logger) -> Path:
    """
    回滚前先创建一个安全快照，防止回滚出错无法恢复。
    调用 snapshot.py 子进程，避免逻辑重复，保证快照一致性。
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    step_name = f"before_rollback_{timestamp}"

    logger.info(f"创建回滚前安全快照: {step_name}")

    if not SNAPSHOT_SCRIPT.exists():
        raise FileNotFoundError(f"snapshot.py 不存在: {SNAPSHOT_SCRIPT}")

    # 用子进程调用 snapshot.py，--no-clean 避免误删其他快照
    result = subprocess.run(
        [sys.executable, str(SNAPSHOT_SCRIPT), "--step", step_name, "--no-clean"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )

    if result.returncode != 0:
        logger.error("安全快照创建失败！")
        logger.error(f"stdout: {result.stdout}")
        logger.error(f"stderr: {result.stderr}")
        raise RuntimeError("回滚前安全快照失败，终止回滚以保证数据安全")

    logger.info("安全快照创建成功")
    # 找到刚创建的快照目录（取最新即可）
    candidates = []
    for d in SNAPSHOTS_ROOT.iterdir():
        if d.is_dir() and (d / "snapshot_meta.json").exists():
            candidates.append(d)
    candidates.sort(key=lambda x: x.name, reverse=True)
    return candidates[0]


def list_snapshots(logger: logging.Logger) -> list:
    """列出所有可回滚快照（带 meta 的才算可用）。"""
    if not SNAPSHOTS_ROOT.exists():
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
            except Exception:
                snapshots.append({
                    "name": d.name,
                    "created_at": "meta损坏",
                    "step_name": "?",
                    "file_count": 0,
                    "total_size_mb": 0,
                })
    snapshots.sort(key=lambda x: x["name"], reverse=True)
    return snapshots


def verify_snapshot_checksums(snapshot_dir: Path, meta: dict, logger: logging.Logger) -> bool:
    """校验快照内关键文件的 checksums 是否匹配 meta 里记录的。"""
    expected = meta.get("checksums", {})
    if not expected:
        logger.warning("meta 里没有 checksums 记录，跳过快照内校验")
        return True

    all_ok = True
    for fname, expected_hash in expected.items():
        fpath = snapshot_dir / fname
        if not fpath.exists():
            logger.error(f"快照里缺少文件: {fname}")
            all_ok = False
            continue
        actual_hash = compute_sha256(fpath)
        if actual_hash != expected_hash:
            logger.error(f"快照内校验失败 {fname}:")
            logger.error(f"  meta 记录: {expected_hash}")
            logger.error(f"  实际计算: {actual_hash}")
            all_ok = False
        else:
            logger.info(f"快照内校验通过: {fname}")
    return all_ok


def safe_remove_dir(path: Path, logger: logging.Logger):
    """安全删除目录。"""
    if not path.exists():
        return
    try:
        shutil.rmtree(path)
    except PermissionError as e:
        logger.error(f"删除目录失败（可能被占用）: {path} - {e}")
        raise


def restore_memories(snapshot_dir: Path, logger: logging.Logger):
    """恢复 memories 目录：先删现有，再从快照复制。"""
    src = snapshot_dir / "memories"
    if not src.exists():
        raise FileNotFoundError(f"快照里没有 memories 目录: {src}")

    logger.info("恢复 memories 目录...")
    if MEMORIES_DIR.exists():
        logger.info(f"删除现有 memories 目录: {MEMORIES_DIR}")
        safe_remove_dir(MEMORIES_DIR, logger)

    logger.info(f"从快照复制 memories: {src} -> {MEMORIES_DIR}")
    shutil.copytree(src, MEMORIES_DIR)
    file_count = sum(1 for f in MEMORIES_DIR.rglob("*") if f.is_file())
    logger.info(f"memories 恢复完成: {file_count} 个文件")


def restore_single_file(
    snapshot_dir: Path,
    fname: str,
    dest: Path,
    logger: logging.Logger,
    is_db: bool = False,
):
    """
    恢复单个文件：先删现有，再从快照复制。
    is_db=True 时遇到占用打印特定警告（memos.db）。
    """
    src = snapshot_dir / fname
    if not src.exists():
        logger.info(f"快照里没有 {fname}，跳过")
        return

    logger.info(f"恢复 {fname}...")
    # 删除现有文件
    if dest.exists():
        try:
            dest.unlink()
        except PermissionError as e:
            if is_db:
                logger.error("memos.db 被占用，请先停止 Memos 服务再回滚")
                logger.error("  服务停止命令示例（按实际部署选）:")
                logger.error("    docker stop memos")
                logger.error("    Stop-Service memos")
                logger.error("    或在任务管理器结束 memos 进程")
                logger.error(f"  错误详情: {e}")
            else:
                logger.error(f"删除 {dest} 失败（被占用）: {e}")
            raise

    # 从快照复制（shutil.copy2 保留元数据）
    try:
        shutil.copy2(src, dest)
        logger.info(f"{fname} 恢复完成 ({format_size(dest.stat().st_size)})")
    except PermissionError as e:
        if is_db:
            logger.error("memos.db 被占用，请先停止 Memos 服务再回滚")
            logger.error(f"  错误详情: {e}")
        else:
            logger.error(f"复制 {fname} 失败: {e}")
        raise


def restore_root_files(snapshot_dir: Path, logger: logging.Logger):
    """恢复根目录下的可选文件（USER.md、SOUL.md 等）。"""
    for fname in ROOT_FILES:
        src = snapshot_dir / fname
        dest = HERMES_ROOT / fname
        if src.exists():
            logger.info(f"恢复 {fname}...")
            if dest.exists():
                dest.unlink()
            shutil.copy2(src, dest)
            logger.info(f"{fname} 恢复完成")
        else:
            logger.info(f"快照里没有 {fname}，跳过（原本就不存在）")


def rollback(snapshot_name: str, logger: logging.Logger) -> bool:
    """执行回滚。返回是否成功。"""
    logger.info("=" * 60)
    logger.info(f"开始回滚流程，目标快照: {snapshot_name}")
    logger.info("=" * 60)

    # 1. 找到快照
    snapshot_dir = find_snapshot(snapshot_name, logger)
    logger.info(f"快照目录: {snapshot_dir}")

    # 2. 读取并校验 meta
    meta_file = snapshot_dir / "snapshot_meta.json"
    with open(meta_file, "r", encoding="utf-8") as f:
        meta = json.load(f)
    logger.info(f"快照创建时间: {meta.get('created_at')}")
    logger.info(f"快照步骤名: {meta.get('step_name')}")
    logger.info(f"文件数: {meta.get('file_count')}, 大小: {meta.get('total_size_mb')} MB")

    # 3. 校验快照内文件 checksums（确保快照本身没坏）
    logger.info("--- 校验快照完整性 ---")
    if not verify_snapshot_checksums(snapshot_dir, meta, logger):
        logger.error("快照本身校验失败！终止回滚")
        return False
    logger.info("快照本身校验通过")

    # 4. 先做安全快照（幂等保护：回滚失败也能再回滚）
    logger.info("--- 创建回滚前安全快照 ---")
    safe_snapshot = create_pre_rollback_snapshot(logger)
    logger.info(f"安全快照: {safe_snapshot.name}")

    # 5. 逐项恢复
    logger.info("--- 开始恢复文件 ---")
    try:
        # 5.1 恢复 memories 目录（含 INDEX.md、所有胶囊）
        restore_memories(snapshot_dir, logger)

        # 5.2 恢复 memos.db（特别注意占用问题）
        restore_single_file(snapshot_dir, "memos.db", MEMOS_DB, logger, is_db=True)

        # 5.3 恢复 facts.json
        restore_single_file(snapshot_dir, "facts.json", FACTS_JSON, logger)

        # 5.4 恢复根目录可选文件
        restore_root_files(snapshot_dir, logger)
    except PermissionError:
        logger.error("恢复过程中遇到权限错误（文件被占用）")
        logger.error(f"安全快照已保留: {safe_snapshot.name}")
        logger.error(f"可用它恢复到回滚前状态: python rollback.py --snapshot {safe_snapshot.name}")
        return False

    # 6. 恢复后校验（确保恢复成功）
    logger.info("--- 恢复后校验 ---")
    expected = meta.get("checksums", {})
    all_ok = True
    for fname, expected_hash in expected.items():
        dest_path = None
        if fname == "memos.db":
            dest_path = MEMOS_DB
        elif fname == "facts.json":
            dest_path = FACTS_JSON
        else:
            # 未来扩展：其他文件
            dest_path = HERMES_ROOT / fname

        if not dest_path.exists():
            logger.error(f"恢复后 {fname} 不存在！")
            all_ok = False
            continue

        actual_hash = compute_sha256(dest_path)
        if actual_hash != expected_hash:
            logger.error(f"恢复后 {fname} 校验失败！")
            logger.error(f"  快照记录: {expected_hash}")
            logger.error(f"  恢复后实际: {actual_hash}")
            all_ok = False
        else:
            logger.info(f"恢复后校验通过: {fname}")

    if not all_ok:
        logger.error("恢复后校验失败！但安全快照已保留")
        logger.error(f"安全快照: {safe_snapshot.name}")
        logger.error(f"可用它回滚: python rollback.py --snapshot {safe_snapshot.name}")
        return False

    logger.info("=" * 60)
    logger.info("回滚成功！")
    logger.info(f"  目标快照: {snapshot_dir.name}")
    logger.info(f"  安全快照: {safe_snapshot.name}（回滚前的状态）")
    logger.info(f"  原快照保留: {snapshot_dir.name}（可再次回滚）")
    logger.info("=" * 60)
    return True


def main():
    parser = argparse.ArgumentParser(
        description="记忆系统回滚工具 - 从快照恢复记忆系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  python rollback.py --snapshot 20260627_220000_step0_before   # 用指定快照回滚
  python rollback.py --snapshot latest                            # 用最新快照回滚
  python rollback.py --list                                        # 列出可回滚的快照

注意：
  - 回滚前会自动创建 before_rollback 安全快照
  - memos.db 被占用时会失败，请先停止 Memos 服务
  - 回滚后原快照保留，可再次回滚
        """,
    )
    parser.add_argument(
        "--snapshot",
        type=str,
        help="快照名（如 20260627_220000_step0_before）或 'latest'",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="列出可回滚的快照",
    )

    args = parser.parse_args()
    logger = setup_logger()

    try:
        if args.list:
            snapshots = list_snapshots(logger)
            if not snapshots:
                print("暂无可回滚快照")
            else:
                print(f"\n{'='*80}")
                print(f"可回滚快照列表（共 {len(snapshots)} 个，新->旧）")
                print(f"{'='*80}")
                print(f"{'快照名':<40} {'创建时间':<22} {'步骤':<25} {'文件数':<8} {'大小(MB)'}")
                print(f"{'-'*40} {'-'*22} {'-'*25} {'-'*8} {'-'*10}")
                for s in snapshots:
                    print(f"{s['name']:<40} {s['created_at']:<22} {str(s['step_name']):<25} {s['file_count']:<8} {s['total_size_mb']}")
                print(f"{'='*80}")
                print("用最新快照回滚: python rollback.py --snapshot latest")
                print("用指定快照回滚: python rollback.py --snapshot <快照名>\n")
            return 0

        if not args.snapshot:
            parser.error("--snapshot 参数是必须的（除非用 --list）")

        success = rollback(args.snapshot, logger)
        return 0 if success else 1

    except Exception as e:
        logger.error(f"回滚操作失败: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
