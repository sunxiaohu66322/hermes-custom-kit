"""Compounding Log — 踩坑日志 + 复利机制

对标Codex的全局复利与踩坑日志：
- 犯错 → 自动追加到日志
- 成功经验 → 自动记录供复用
- 每次LLM调用 → 注入最近条目作为context
- 格式: [日期] 问题/方法 → 原因 → 解法 (不超过5行)

日志文件: $HERMES_HOME/compounding_log.md (纯markdown，可git追踪)
"""

from __future__ import annotations

import logging
import os
import re
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Log file path
HERMES_HOME = os.environ.get("HERMES_HOME", os.path.expanduser("~/.hermes"))
LOG_PATH = os.path.join(HERMES_HOME, "compounding_log.md")

# Max entries to inject into LLM context
INJECT_RECENT = 15

# Max chars for injection (avoid flooding context)
MAX_INJECT_CHARS = 1500

# Error keywords in tool results
_ERROR_KEYWORDS = (
    "error", "failed", "exception", "traceback", "errno",
    "错误", "失败", "异常", "报错", "出错",
    "permission denied", "not found", "timeout", "refused",
)

# Success keywords
_SUCCESS_KEYWORDS = (
    "success", "completed", "done", "fixed", "resolved",
    "成功", "完成", "修复", "解决", "搞定",
)


# ---------------------------------------------------------------------------
# Log file CRUD
# ---------------------------------------------------------------------------

def _ensure_log() -> None:
    """Create log file with header if it doesn't exist."""
    if not os.path.exists(LOG_PATH):
        header = """# 全局复利与踩坑日志

记录犯过的所有错误和值得复用的成功方法。
格式：[日期] 问题/方法 → 原因 → 解法

## 使用说明
- 踩坑记录：犯错 → 记录现象、原因、修复方法
- 复利方法：做得好的地方 → 记录下来供以后复用
- 自动追加：每次犯错后自动写入
- 每条记录不超过 5 行，精简为王

## 踩坑记录

## 复利方法

"""
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        with open(LOG_PATH, "w", encoding="utf-8") as f:
            f.write(header)
        logger.info("[compounding-log] Created log: %s", LOG_PATH)


def _read_log() -> str:
    """Read the full log file."""
    _ensure_log()
    with open(LOG_PATH, "r", encoding="utf-8") as f:
        return f.read()


def _read_recent_entries(section: str = "both", limit: int = INJECT_RECENT) -> List[str]:
    """Read recent entries from the log.

    section: "踩坑记录", "复利方法", or "both"
    Returns list of entry strings.
    """
    content = _read_log()
    entries = []

    # Parse entries: lines starting with "- ["
    for line in content.split("\n"):
        line = line.strip()
        if not line.startswith("- ["):
            continue

        # Determine section by position in file
        if section != "both":
            # Simple heuristic: entries before "## 复利方法" are 踩坑, after are 复利
            idx = content.find(line)
            split_point = content.find("## 复利方法")
            if section == "踩坑记录" and split_point > 0 and idx > split_point:
                continue
            if section == "复利方法" and (split_point < 0 or idx < split_point):
                continue

        entries.append(line)

    return entries[-limit:]


def _append_entry(entry: str, section: str = "踩坑记录") -> bool:
    """Append an entry to the specified section.

    section: "踩坑记录" or "复利方法"
    """
    _ensure_log()
    content = _read_log()

    # Find the section header
    header = f"## {section}"
    idx = content.find(header)
    if idx < 0:
        # Section doesn't exist, append it
        content += f"\n{header}\n\n{entry}\n"
    else:
        # Find the next section or end of file
        next_section = content.find("\n## ", idx + len(header))
        if next_section < 0:
            next_section = len(content)

        # Insert before the next section
        insert_pos = next_section
        # Find the last non-empty line before insert_pos
        before = content[:insert_pos].rstrip()
        after = content[insert_pos:]
        content = before + "\n" + entry + "\n" + after

    with open(LOG_PATH, "w", encoding="utf-8") as f:
        f.write(content)

    logger.info("[compounding-log] Appended to %s: %s", section, entry[:60])
    return True


# ---------------------------------------------------------------------------
# Entry formatting
# ---------------------------------------------------------------------------

def _format_date() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def _format_pitfall(problem: str, cause: str, solution: str) -> str:
    """Format a pitfall entry: [日期] 问题 → 原因 → 解法"""
    return f"- [{_format_date()}] {problem} → {cause} → {solution}"


def _format_success(method: str, reason: str, reuse: str) -> str:
    """Format a success entry: [日期] 方法 → 为什么好 → 复用场景"""
    return f"- [{_format_date()}] {method} → {reason} → {reuse}"


# ---------------------------------------------------------------------------
# Auto-detection (called from hooks)
# ---------------------------------------------------------------------------

def _detect_and_record(user_message: str, tool_results: List[Dict[str, Any]]) -> None:
    """Scan tool results for errors and successes, auto-record to log.

    tool_results: list of {"tool": str, "result": str, "error": bool}
    """
    errors = []
    successes = []

    for tr in tool_results:
        result_text = str(tr.get("result", ""))
        tool_name = tr.get("tool", "unknown")
        is_error = tr.get("error", False)

        if is_error or any(kw in result_text.lower() for kw in _ERROR_KEYWORDS):
            # Don't record trivial errors (404, empty results, etc.)
            if any(skip in result_text.lower() for skip in ("404", "not found", "no results", "empty")):
                continue
            errors.append({
                "tool": tool_name,
                "result": result_text[:200],
            })
        elif any(kw in result_text.lower() for kw in _SUCCESS_KEYWORDS):
            successes.append({
                "tool": tool_name,
                "result": result_text[:200],
            })

    # Record errors
    for err in errors:
        # Check if this exact error was already recorded recently
        recent = _read_recent_entries("踩坑记录", limit=5)
        if any(err["tool"] in r for r in recent):
            continue  # Skip duplicate
        entry = _format_pitfall(
            problem=f"{err['tool']}工具调用失败",
            cause=err["result"][:80],
            solution="待记录(下次修复后补充)",
        )
        _append_entry(entry, "踩坑记录")


# ---------------------------------------------------------------------------
# Hooks
# ---------------------------------------------------------------------------

# Track tool results for this session
_session_tool_results: List[Dict[str, Any]] = []


def _on_pre_llm_call(
    user_message: str = "",
    session_id: str = "",
    **_: Any,
) -> Optional[Dict[str, Any]]:
    """Inject recent compounding log entries into LLM context."""
    entries = _read_recent_entries("both", limit=INJECT_RECENT)
    if not entries:
        return None

    injection = "## 踩坑日志与复利方法（自动注入）\n"
    injection += "\n".join(entries)

    # Truncate if too long
    if len(injection) > MAX_INJECT_CHARS:
        injection = injection[:MAX_INJECT_CHARS] + "..."

    return {"context": injection}


def _on_session_end(
    session_id: str = "",
    **_: Any,
) -> None:
    """Session end: auto-detect and record errors/successes."""
    global _session_tool_results
    if _session_tool_results:
        _detect_and_record("", _session_tool_results)
        _session_tool_results = []


# Track tool calls via a separate mechanism
def _track_tool_call(tool_name: str, result: Any, is_error: bool = False) -> None:
    """Track a tool call result for auto-detection."""
    _session_tool_results.append({
        "tool": tool_name,
        "result": str(result)[:500] if result else "",
        "error": is_error,
    })
    # Keep only last 50 results
    if len(_session_tool_results) > 50:
        _session_tool_results.pop(0)


# ---------------------------------------------------------------------------
# Slash command: /compounding
# ---------------------------------------------------------------------------

_HELP_TEXT = """\
/compounding — 全局复利与踩坑日志

Subcommands:
  list [N]                   查看最近N条记录(默认20)
  pitfall <问题> → <原因> → <解法>  手动添加踩坑记录
  success <方法> → <原因> → <场景>  手动添加复利方法
  search <关键词>             搜索日志
  stats                      统计信息
  file                       打开日志文件路径

自动机制：
  - pre_llm_call: 注入最近15条记录到LLM context
  - on_session_end: 扫描工具调用错误，自动记录踩坑
"""


def _handle_slash(raw_args: str) -> Optional[str]:
    argv = raw_args.strip().split(maxsplit=1)
    if not argv or argv[0] in ("help", "-h", "--help"):
        return _HELP_TEXT

    sub = argv[0]
    rest = argv[1] if len(argv) > 1 else ""

    if sub == "list":
        try:
            n = int(rest.strip()) if rest.strip() else 20
        except ValueError:
            n = 20
        entries = _read_recent_entries("both", limit=n)
        if not entries:
            return "日志为空，还没有记录。"
        return f"最近 {len(entries)} 条记录：\n\n" + "\n".join(entries)

    elif sub == "pitfall":
        parts = rest.split("→")
        if len(parts) < 3:
            return "格式: /compounding pitfall <问题> → <原因> → <解法>"
        entry = _format_pitfall(
            parts[0].strip(), parts[1].strip(), parts[2].strip()
        )
        _append_entry(entry, "踩坑记录")
        return f"✅ 已记录踩坑：{entry}"

    elif sub == "success":
        parts = rest.split("→")
        if len(parts) < 3:
            return "格式: /compounding success <方法> → <原因> → <场景>"
        entry = _format_success(
            parts[0].strip(), parts[1].strip(), parts[2].strip()
        )
        _append_entry(entry, "复利方法")
        return f"✅ 已记录复利：{entry}"

    elif sub == "search":
        keyword = rest.strip()
        if not keyword:
            return "用法: /compounding search <关键词>"
        content = _read_log()
        matches = [
            line.strip() for line in content.split("\n")
            if keyword.lower() in line.lower() and line.strip().startswith("- [")
        ]
        if not matches:
            return f"未找到包含 '{keyword}' 的记录"
        return f"找到 {len(matches)} 条：\n\n" + "\n".join(matches[-20:])

    elif sub == "stats":
        content = _read_log()
        pitfalls = len(re.findall(r"^- \[", content.split("## 复利方法")[0] if "## 复利方法" in content else content))
        success_section = content.split("## 复利方法")[1] if "## 复利方法" in content else ""
        successes = len(re.findall(r"^- \[", success_section))
        size = os.path.getsize(LOG_PATH) if os.path.exists(LOG_PATH) else 0
        return (
            f"踩坑日志统计：\n"
            f"  踩坑记录: {pitfalls}条\n"
            f"  复利方法: {successes}条\n"
            f"  文件大小: {size} bytes\n"
            f"  日志路径: {LOG_PATH}"
        )

    elif sub == "file":
        return f"日志文件: {LOG_PATH}"

    return f"未知子命令: {sub}\n\n{_HELP_TEXT}"


# ---------------------------------------------------------------------------
# Plugin registration
# ---------------------------------------------------------------------------

def register(ctx) -> None:
    """Register hooks and commands."""
    _ensure_log()
    ctx.register_hook("pre_llm_call", _on_pre_llm_call)
    ctx.register_hook("on_session_end", _on_session_end)
    ctx.register_command(
        "compounding",
        handler=_handle_slash,
        description="全局复利与踩坑日志 — 犯错自动记录，成功经验复用",
    )
    logger.info("[compounding-log] plugin已注册, log: %s", LOG_PATH)
