"""L0 文件容量校验

用途:校验 L0(MEMORY.md / USER.md / shared_rules.md)字符数不超 Hermes 原生上限。
超容会导致 Hermes 启动时截断或加载失败,必须提前发现。

Hermes 原生限制(不可突破):
- MEMORY.md       ≤ 2200 字符
- USER.md         ≤ 1375 字符
- shared_rules.md ≤ 3000 字符(规划中,可调)

CLI 用法:
    python validate_l0.py                    # 校验所有 L0,超容 exit 1
    python validate_l0.py --file MEMORY.md   # 校验单个
    python validate_l0.py --json             # 输出 JSON 格式(给其他程序读)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple


# ---- 配置 ----
# 每个 L0 文件:(候选路径列表, 字符上限)
# 候选路径按优先级排列,第一个存在的文件被校验。
# 两个都不存在则按 0 字符处理(不算超容,但状态标记 missing)。
# 说明:MEMORY.md/USER.md 实际在 memories/ 子目录,
#       但历史上也在根目录存在过,所以两个位置都查,根目录优先。
L0_FILES: Dict[str, Tuple[List[Path], int]] = {
    "MEMORY.md": (
        [
            Path(r"/home/simon/.hermes\MEMORY.md"),  # 根目录(优先)
            Path(r"/home/simon/.hermes\memories\MEMORY.md"),  # memories 子目录(fallback)
        ],
        2200,
    ),
    "USER.md": (
        [
            Path(r"/home/simon/.hermes\USER.md"),  # 根目录(优先)
            Path(r"/home/simon/.hermes\memories\USER.md"),  # memories 子目录(fallback)
        ],
        1375,
    ),
    "shared_rules.md": (
        [
            Path(r"/home/simon/.hermes\memories\shared_rules.md"),  # memories 子目录(优先)
            Path(r"/home/simon/.hermes\shared_rules.md"),  # 根目录(fallback)
        ],
        3000,
    ),
}


class L0OverflowError(Exception):
    """L0 文件超容错误"""

    def __init__(
        self,
        file_name: str,
        current: int,
        limit: int,
        path: Optional[Path] = None,
    ):
        self.file_name = file_name
        self.current = current
        self.limit = limit
        self.path = path
        super().__init__(
            f"{file_name} 超容: {current}/{limit} 字符 "
            f"(超出 {current - limit} 字符)"
            + (f" @ {path}" if path else "")
        )


def _resolve_path(candidates: List[Path]) -> Optional[Path]:
    """从候选路径列表中找第一个存在的文件,都不存在返回 None"""
    for p in candidates:
        try:
            if p.exists() and p.is_file():
                return p
        except OSError:
            continue
    return None


def _count_chars(file_path: Path) -> int:
    """读取文件内容并返回字符数(中文算 1 字符,不是字节数)"""
    try:
        content = file_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        # 读不了按 0 处理(调用方应已确认文件存在,这里是兜底)
        return 0
    return len(content)


def validate_l0_size(file_path: Path) -> None:
    """校验单个 L0 文件大小,超容 raise L0OverflowError

    参数:
        file_path: L0 文件路径(必须是实际存在的文件)
    注意:
        - 此函数按 L0_FILES 中的配置查找匹配的 limit。
        - 若文件名不在 L0_FILES 配置中,raise ValueError。
        - 若文件不存在,按 0 字符处理(不抛错,因为文件可能还在规划中)。
    """
    file_name = file_path.name
    if file_name not in L0_FILES:
        raise ValueError(
            f"未知的 L0 文件: {file_name} "
            f"(支持的 L0 文件: {list(L0_FILES.keys())})"
        )
    _, limit = L0_FILES[file_name]
    current = _count_chars(file_path) if file_path.exists() else 0
    if current > limit:
        raise L0OverflowError(file_name, current, limit, file_path)


def validate_all_l0(base_dir: Optional[Path] = None) -> Dict[str, Dict]:
    """校验所有 L0 文件,返回 {filename: {current, limit, status, path}}

    参数:
        base_dir: 若传入,则只在该目录下查找 L0 文件(覆盖硬编码路径,用于测试)。
                  若为 None,使用 L0_FILES 中硬编码的候选路径。
    返回:
        {
            "MEMORY.md": {"current": 1234, "limit": 2200, "status": "ok", "path": "..."},
            ...
        }
    status 取值:
        - ok:       文件存在且未超容
        - overflow: 文件存在但超容
        - missing:  文件不存在(规划中,按 0 字符处理)
    """
    result: Dict[str, Dict] = {}
    for name, (candidates, limit) in L0_FILES.items():
        # base_dir 传入时覆盖候选路径(只在该目录下找)
        if base_dir is not None:
            search_paths = [Path(base_dir) / name]
        else:
            search_paths = candidates
        path = _resolve_path(search_paths)
        if path is None:
            result[name] = {
                "current": 0,
                "limit": limit,
                "status": "missing",
                "path": None,
            }
            continue
        current = _count_chars(path)
        status = "overflow" if current > limit else "ok"
        result[name] = {
            "current": current,
            "limit": limit,
            "status": status,
            "path": str(path),
        }
    return result


def get_l0_usage(base_dir: Optional[Path] = None) -> Dict[str, Dict]:
    """获取 L0 使用情况(不抛异常,只返回数据)

    与 validate_all_l0 返回相同结构,但永远不会抛 L0OverflowError。
    用于"只想看数据,不想被异常打断"的场景。
    """
    return validate_all_l0(base_dir)


def _format_text_report(usage: Dict[str, Dict]) -> str:
    """格式化为人类可读的文本报告"""
    lines = []
    lines.append("=" * 70)
    lines.append("L0 文件容量校验报告")
    lines.append("=" * 70)
    for name, info in usage.items():
        cur = info["current"]
        lim = info["limit"]
        pct = (cur / lim * 100) if lim > 0 else 0.0
        status_icon = {"ok": "✓", "overflow": "✗", "missing": "?"}[info["status"]]
        path_str = info["path"] or "(不存在)"
        lines.append(
            f"[{status_icon}] {name:18s} {cur:5d}/{lim:5d} 字符 "
            f"({pct:5.1f}%)  {path_str}"
        )
    lines.append("=" * 70)
    # 汇总
    overflow_count = sum(1 for v in usage.values() if v["status"] == "overflow")
    missing_count = sum(1 for v in usage.values() if v["status"] == "missing")
    if overflow_count > 0:
        lines.append(f"✗ 有 {overflow_count} 个文件超容,必须精简!")
    elif missing_count > 0:
        lines.append(
            f"? 有 {missing_count} 个文件尚未创建(规划中),其余正常"
        )
    else:
        lines.append("✓ 全部 L0 文件容量正常")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    """CLI 入口,返回退出码:0=正常,1=有超容,2=参数错误"""
    parser = argparse.ArgumentParser(
        description="校验 L0 文件(MEMORY.md/USER.md/shared_rules.md)字符数是否超容"
    )
    parser.add_argument(
        "--file",
        type=str,
        default=None,
        help="只校验单个 L0 文件(传入文件名,如 MEMORY.md)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="输出 JSON 格式(给其他程序读)",
    )
    args = parser.parse_args(argv)

    # 单文件模式
    if args.file:
        if args.file not in L0_FILES:
            print(
                f"错误: 未知 L0 文件 '{args.file}',"
                f"支持: {list(L0_FILES.keys())}"
            )
            return 2
        candidates, limit = L0_FILES[args.file]
        path = _resolve_path(candidates)
        if path is None:
            data = {
                args.file: {
                    "current": 0,
                    "limit": limit,
                    "status": "missing",
                    "path": None,
                }
            }
        else:
            current = _count_chars(path)
            data = {
                args.file: {
                    "current": current,
                    "limit": limit,
                    "status": "overflow" if current > limit else "ok",
                    "path": str(path),
                }
            }
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print(_format_text_report(data))
        return 1 if data[args.file]["status"] == "overflow" else 0

    # 全部校验模式
    usage = get_l0_usage()
    if args.json:
        print(json.dumps(usage, ensure_ascii=False, indent=2))
    else:
        print(_format_text_report(usage))

    # 超容则退出码 1
    has_overflow = any(v["status"] == "overflow" for v in usage.values())
    return 1 if has_overflow else 0


if __name__ == "__main__":
    sys.exit(main())
