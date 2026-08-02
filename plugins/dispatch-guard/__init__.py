"""dispatch_guard — Hermes plugin that enforces task delegation for coding work.

Problem: Hermes main agent tends to do coding work itself instead of
dispatching via delegate_task. This hook intercepts coding-tool calls
from orchestrator-role agents and injects a context reminder + audit log.

Hooks:
  - pre_tool_call: intercept write_file/patch/terminal with code patterns
  - post_tool_call: audit delegate_task results + track delegation metrics

Routing table (主人确认的分工):
  - 编码/写代码/修bug/重构/实现新功能 → developer_main (Claude Code ACP)
  - 影响分析/代码审查/3+文件并行修改 → developer_secondary (Codex)
  - 批量低消耗操作(字段重命名等) → coder_worker (glm-4.7-flash)
  - 测试执行 → tester
  - 代码审查 → reviewer

Changelog:
  v1.1: 扩展CODING_TERMINAL_PATTERNS + 审计日志
  v1.2: post_tool_call验证delegate + 健康检查 + 派发度量 + 硬阻断 + 漂移检测
  v1.6: terminal代码编辑拦截 + read_file代码文件监控 + 主会话(default)不再豁免terminal代码操作
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import time
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# ===== 配置 =====

# 硬阻断开关：环境变量 DISPATCH_GUARD_BLOCK=1 启用
BLOCK_MODE = os.environ.get("DISPATCH_GUARD_BLOCK", "").strip() in ("1", "true", "yes")

# Tools that are "coding tools" — orchestrators should not use these directly
CODING_TOOLS = {"write_file", "patch", "execute_code", "read_file"}

# v1.6: Code file extensions — reading these repeatedly without delegating = violation
CODING_FILE_EXTENSIONS = frozenset({
    ".py", ".js", ".ts", ".tsx", ".jsx", ".sh", ".bash", ".zsh",
    ".go", ".rs", ".java", ".kt", ".c", ".cpp", ".h", ".hpp",
    ".rb", ".php", ".swift", ".dart", ".lua", ".r", ".R",
    ".sql", ".pl", ".pm", ".m", ".mm", ".scala", ".clj",
    ".html", ".css", ".scss", ".less", ".vue", ".svelte",
})

# Non-code file extensions — Hermes can write these directly (docs, configs, logs)
NON_CODE_EXTENSIONS = frozenset({
    ".md", ".txt", ".json", ".yaml", ".yml", ".toml",
    ".csv", ".tsv", ".log", ".ini", ".cfg", ".conf",
    ".xml", ".html", ".css", ".rst", ".adoc",
})

# terminal commands that look like coding (vs sysadmin)
CODING_TERMINAL_PATTERNS = [
    r"\bpython\b.*\.py",           # running python scripts
    r"\bpip\s+install\b",          # installing packages
    r"\bnpm\s+(install|run|test)", # npm operations
    r"\bgit\s+commit\b",           # committing code (model should delegate)
    r"\bpytest\b",                 # running tests
    r"\bmaven\b",                  # java builds
    r"\bcargo\b",                  # rust builds
    r"\bgcc\b|\bclang\b",         # C/C++ compilation
    r"\bgo\s+(run|build|test)\b",  # Go operations
    r"\bnode\b.*\.js",             # running node scripts
    # v1.1 新增（echo/printf 的纯重定向检测改由 _extract_redirect_target 判定扩展名）
    r"\bcat\s*>\s*",               # cat > file (heredoc redirect，多为代码生成)
    r"\bnode\s+-e\b",             # node -e 'inline code'
    r"\bmake\b",                   # make build
    r"\bcmake\b",                  # cmake
    r"\bdeno\b",                   # deno runtime
    r"\bbun\b",                    # bun runtime
    r"\bdotnet\b\s+build",         # .NET build
    # v1.4: 操作型命令（应派墨工/Codex）
    r"\bsystemctl\s+(start|stop|restart|enable|disable)\b",  # 服务管理
    r"\bnssm\s+(install|start|stop|restart|remove)\b",       # Windows服务
    r"\bnetsh\s+(interface|advfirewall)\b",                   # 网络配置
    r"\bschtasks\s+/(create|change|delete)\b",               # 计划任务
    r"\breg\s+(add|delete|import)\b",                        # 注册表
    r"\bnet\s+(start|stop)\b",                                # Windows服务
    r"\bchoco\s+install\b",                                   # Chocolatey
    r"\bwinget\s+install\b",                                  # Winget
    r"\bapt\s+(install|remove|purge)\b",                     # apt
    r"\bdocker\s+(run|build|compose|stop|rm)\b",             # Docker
    r"\bnginx\s+-s\s+(reload|stop|start)\b",                # Nginx
]

_CODING_RE = [re.compile(p, re.IGNORECASE) for p in CODING_TERMINAL_PATTERNS]

# v1.7: 重定向目标文件扩展名检测 —— echo/printf > code.py 视为编码
_REDIRECT_RE = re.compile(r"(?:>>|>)\s*(\S+)")
_CODE_EXTS = {
    ".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx",
    ".go", ".rs", ".java", ".c", ".cpp", ".cc", ".h", ".hpp",
    ".cs", ".rb", ".php", ".swift", ".kt", ".scala", ".lua",
    ".sh", ".bash", ".zsh", ".ps1", ".sql",
}

# v1.6: Track read_file violations per session (reading code files without delegating)
_read_file_violation_count: Dict[str, int] = {}
MAX_READ_FILE_VIOLATIONS = 3  # After 3 reads of code files, block and remind to delegate

# Profile names that ARE allowed to code (workers, not orchestrators)
CODING_PROFILES = {
    "swf-developer_main",
    "swf-developer_secondary",
    "swf-coder_worker",
    "swf-tester",
    # "default" removed: default (Hermes) must delegate coding to luban/mogong
}

# Audit + metrics directories
_hermes_home = os.environ.get("HERMES_HOME", os.path.expanduser("~/.hermes"))
AUDIT_DIR = Path(_hermes_home) / ".dispatch_audit"
METRICS_DIR = Path(_hermes_home) / ".dispatch_metrics"

# Claude CLI binary name
CLAUDE_CLI = "claude"

# ===== 核心逻辑 =====

def _extract_redirect_target(command: str) -> str:
    """提取终端命令中 > 或 >> 后面的重定向目标文件路径，无则返回空串。

    仅取第一个重定向目标（`cmd > a > b` 罕见，按首个判定即可）。
    """
    if not command:
        return ""
    m = _REDIRECT_RE.search(command)
    return m.group(1) if m else ""


def _is_coding_terminal_command(args: dict) -> bool:
    """Check if a terminal command looks like coding work."""
    cmd = args.get("command", "") or ""
    if not cmd:
        return False
    for pattern in _CODING_RE:
        if pattern.search(cmd):
            return True
    # 重定向到代码文件扩展名（echo 'x' > test.py）视为编码
    target = _extract_redirect_target(cmd)
    if target:
        ext = os.path.splitext(target)[1].lower()
        if ext in _CODE_EXTS:
            return True
    return False


def _get_profile(session_id: str = "") -> str:
    """Get the current agent's profile name from env."""
    return os.environ.get("HERMES_PROFILE", "default")


def _write_audit(record: dict):
    """Append a record to today's audit log."""
    try:
        AUDIT_DIR.mkdir(parents=True, exist_ok=True)
        audit_file = AUDIT_DIR / f"{time.strftime('%Y%m%d')}.jsonl"
        with open(audit_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception:
        logger.debug("dispatch_guard: failed to write audit log", exc_info=True)


def _write_metrics(record: dict):
    """Append a delegation metric record."""
    try:
        METRICS_DIR.mkdir(parents=True, exist_ok=True)
        metrics_file = METRICS_DIR / f"{time.strftime('%Y%m%d')}.jsonl"
        with open(metrics_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception:
        logger.debug("dispatch_guard: failed to write metrics", exc_info=True)


def _audit_violation(profile: str, tool_name: str, command_hint: str, session_id: str = "", blocked: bool = False):
    """Record a violation to the audit log."""
    _write_audit({
        "type": "violation",
        "ts": time.time(),
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "profile": profile,
        "tool": tool_name,
        "hint": command_hint[:100],
        "session": session_id[:16] if session_id else "",
        "blocked": blocked,
    })


def _build_dispatch_reminder(tool_name: str, command_hint: str = "") -> str:
    """Build the context injection message."""
    parts = [
        "🚫 [dispatch-guard] 检测到编码操作，但当前角色是统筹/编排角色，不应该自己写代码！",
        "",
        "请立即使用 delegate_task 派发任务：",
        "",
    ]
    if tool_name == "terminal" and command_hint:
        parts.append(f"  检测到的命令: {command_hint[:80]}")

    parts.extend([
        "",
        "📋 派发路由表：",
        "  - 写代码/修bug/重构/实现新功能 → delegate_task(goal=..., role='leaf')  # → 鲁班 (Claude Code CLI)",
        "  - 影响分析/代码审查/3+文件并行 → delegate_task(goal=..., role='leaf')  # → 墨工 (Codex CLI)",
        "  - 安装/部署/配置修改/服务管理 → delegate_task(goal=..., role='leaf')  # → 墨工 (Codex CLI)",
        "  - 批量低消耗操作(重命名等)   → delegate_task(goal=..., role='leaf')  # → coder_worker",
        "  - 跑测试                     → delegate_task(goal=..., role='leaf')  # → tester",
        "  - 代码审查                   → delegate_task(goal=..., role='leaf')  # → reviewer",
        "",
        "⚠️ 统筹角色(lead_agent/PM)的职责是：拆任务、派发、监控、收尾。不是自己写代码！",
    ])
    return "\n".join(parts)


# ===== Hooks =====

def _on_pre_tool_call(
    session_id: str = "",
    tool_name: str = "",
    tool_args: Any = None,
    **kw,
) -> Optional[Dict[str, str]]:
    """Hook: intercept coding-tool calls from orchestrator profiles."""
    profile = _get_profile(session_id)

    # If this is a coding-allowed profile, no intervention
    if profile in CODING_PROFILES:
        return None

    # Check if this is a coding tool
    is_coding = False
    command_hint = ""

    if tool_name in ("write_file", "patch", "execute_code"):
        is_coding = True
        if isinstance(tool_args, dict):
            path = tool_args.get("path", "") or tool_args.get("file_path", "")
            if path:
                command_hint = f"{tool_name} → {path}"
                # Non-code files (docs, configs, logs) are exempt
                ext = "." + path.rsplit(".", 1)[-1] if "." in path else ""
                if ext in NON_CODE_EXTENSIONS:
                    is_coding = False
    elif tool_name == "read_file":
        # v1.6: Track repeated reads of code files — indicates Hermes is studying
        # code instead of delegating. After MAX_READ_FILE_VIOLATIONS, block.
        if isinstance(tool_args, dict):
            path = tool_args.get("path", "") or tool_args.get("file_path", "")
            if path:
                ext = "." + path.rsplit(".", 1)[-1] if "." in path else ""
                if ext in CODING_FILE_EXTENSIONS:
                    sid = session_id or "default"
                    _read_file_violation_count[sid] = _read_file_violation_count.get(sid, 0) + 1
                    count = _read_file_violation_count[sid]
                    if count > MAX_READ_FILE_VIOLATIONS:
                        is_coding = True
                        command_hint = f"read_file → {path} (#{count} code file read)"
                    else:
                        _audit_violation(profile, "read_file", f"{path} (code file read #{count})",
                                       session_id, blocked=False, reason=f"code_file_read_{count}")
    elif tool_name == "terminal":
        if isinstance(tool_args, dict) and _is_coding_terminal_command(tool_args):
            is_coding = True
            command_hint = tool_args.get("command", "")[:80]

    if not is_coding:
        return None

    # v1.5: Simple code exemption — small edits (<20 lines) are OK for default profile
    # Complex coding (>20 lines or multi-file) must still delegate to luban
    if tool_name in ("write_file", "patch") and isinstance(tool_args, dict):
        content_str = str(tool_args.get("content", "") or tool_args.get("new_string", "") or "")
        line_count = content_str.count("\n") + 1 if content_str.strip() else 0
        if line_count <= 20 and profile == "default":
            _audit_violation(profile, tool_name, command_hint, session_id, blocked=False, reason="small_edit_exempt")
            return None  # Allow small edits without delegation

    # Orchestrator trying to code
    msg = _build_dispatch_reminder(tool_name, command_hint)

    # v1.3: 硬阻断模式 — 非default+非编码profile + BLOCK_MODE开启时
    # 契约修正: plugins.py 的 pre_tool_call dispatcher 只认 {"action":"block","message":...},
    # 旧版 {"block":True} 从未被识别,硬阻断形同虚设。改成正确契约。
    if BLOCK_MODE:
        # All profiles including default must delegate coding tasks
        _audit_violation(profile, tool_name, command_hint, session_id, blocked=True)
        logger.warning(
            "dispatch_guard: BLOCKED coding tool %s from profile %s (session %s)",
            tool_name, profile, session_id,
        )
        return {"action": "block", "message": msg}

    # 软提醒 + 审计 (BLOCK_MODE 关时只审计不干预 — dispatcher 不支持 context 注入,
    # 返回 None 让调用通过;违规已记入 audit log)
    _audit_violation(profile, tool_name, command_hint, session_id, blocked=False)
    logger.info(
        "dispatch_guard: coding tool %s from profile %s (session %s) — audit-only (BLOCK_MODE off)",
        tool_name, profile, session_id,
    )
    return None


def _on_post_tool_call(
    session_id: str = "",
    tool_name: str = "",
    tool_args: Any = None,
    tool_result: Any = None,
    **kw,
) -> None:
    """Hook: audit delegate_task results + track delegation metrics."""
    if tool_name != "delegate_task":
        return

    profile = _get_profile(session_id)

    # Parse result for metrics
    result_str = str(tool_result) if tool_result else ""
    result_preview = result_str[:200] if result_str else ""

    # Detect which model was actually used
    actual_model = "unknown"
    if "claude" in result_str.lower() or "copilot-acp" in result_str.lower():
        actual_model = "claude_code"
    elif "glm-4.7-flash" in result_str:
        actual_model = "glm-4.7-flash"
    elif "glm-5.2" in result_str or "xopglm52" in result_str:
        actual_model = "glm-5.2"
    elif "codex" in result_str.lower():
        actual_model = "codex"

    # Record delegation metric
    _write_metrics({
        "type": "delegation",
        "ts": time.time(),
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "profile": profile,
        "actual_model": actual_model,
        "session": session_id[:16] if session_id else "",
        "result_len": len(result_str),
        "success": "error" not in result_str.lower()[:100],
    })

    # Check if delegation went to wrong model (should be claude_code for coding)
    if profile in ("swf-lead_agent", "swf-project_manager"):
        if actual_model not in ("claude_code", "unknown"):
            logger.warning(
                "dispatch_guard: delegate_task from %s went to %s instead of Claude Code!",
                profile, actual_model,
            )
            _write_audit({
                "type": "wrong_route",
                "ts": time.time(),
                "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                "profile": profile,
                "expected": "claude_code",
                "actual": actual_model,
                "session": session_id[:16] if session_id else "",
            })


# ===== 健康检查 =====

def _check_claude_cli() -> bool:
    """Check if Claude CLI is available on PATH."""
    return shutil.which(CLAUDE_CLI) is not None


# ===== 配置漂移检测 =====

def _check_config_drift():
    """Check if profiles are in sync with main config on key parameters."""
    try:
        main_cfg_path = Path(_hermes_home) / "config.yaml"
        if not main_cfg_path.exists():
            return

        # Read main config for expected values
        main_text = main_cfg_path.read_text(encoding="utf-8")
        expected_turns = None
        for line in main_text.splitlines():
            if re.match(r'\s*max_turns:\s*\d+', line):
                expected_turns = re.search(r'(\d+)', line).group(1)
                break

        if not expected_turns:
            return

        # Check each profile
        profiles_dir = Path(_hermes_home) / "profiles"
        if not profiles_dir.exists():
            return

        drift_found = False
        for pdir in sorted(profiles_dir.iterdir()):
            if not pdir.is_dir() or not pdir.name.startswith("swf-"):
                continue
            pfile = pdir / "config.yaml"
            if not pfile.exists():
                continue
            ptext = pfile.read_text(encoding="utf-8")
            for line in ptext.splitlines():
                if re.match(r'\s*max_turns:\s*\d+', line):
                    p_turns = re.search(r'(\d+)', line).group(1)
                    if p_turns != expected_turns:
                        logger.warning(
                            "dispatch_guard: config drift! %s has max_turns=%s but main config has %s",
                            pdir.name, p_turns, expected_turns,
                        )
                        drift_found = True
                    break

        if drift_found:
            _write_audit({
                "type": "config_drift",
                "ts": time.time(),
                "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                "detail": f"profiles out of sync with main config (expected max_turns={expected_turns})",
            })
    except Exception:
        logger.debug("dispatch_guard: config drift check failed", exc_info=True)


# ===== 注册 =====

def register(ctx) -> None:
    """Register hooks with the Hermes plugin system."""
    ctx.register_hook("pre_tool_call", _on_pre_tool_call)
    ctx.register_hook("post_tool_call", _on_post_tool_call)

    # 健康检查
    if _check_claude_cli():
        logger.info("dispatch_guard: Claude CLI found on PATH ✓")
    else:
        logger.warning("dispatch_guard: Claude CLI NOT found on PATH! delegate_task will NOT route to Claude Code!")

    # 配置漂移检测
    _check_config_drift()

    block_status = "ON (set DISPATCH_GUARD_BLOCK= to disable)" if BLOCK_MODE else "OFF (set DISPATCH_GUARD_BLOCK=1 to enable)"
    logger.info("dispatch_guard v1.6: registered — delegation enforcement + audit + metrics + block=%s", block_status)
