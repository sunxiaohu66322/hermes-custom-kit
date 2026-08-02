"""api_gateway_guard --- Hermes plugin that hard-blocks any AI from modifying
the 101 production gateway.

Problem: Hermes agents have repeatedly SSH into 192.168.0.101 and modified
gateway-101 production files (dongfeng-config.json, v3.js, vision-passthrough),
causing total API outages across all agents (Codex/Claude/Hermes).

This hook intercepts terminal commands and write_file/patch calls that target
gateway-101 / dongfeng / xfyun-gateway / vision-passthrough, and hard-blocks
write operations. Read-only operations (curl GET, cat, grep, systemctl status)
are allowed.

Hook:
  - pre_tool_call: block terminal SSH/SCP write ops + write_file/patch to gateway paths

Changelog:
  v1.0: initial release
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

GATEWAY_PATH_PATTERNS = [
    r"gateway-101",
    r"dongfeng",
    r"vision-passthrough",
    r"xfyun-gateway",
    r"xfyun-ccswitch",
    r"xfyun_gw",
]

WRITE_OPERATION_PATTERNS = [
    r"\bscp\b",
    r"\brsync\b",
    r"\bssh\b.*\btee\b",
    r"\bssh\b.*\bcat\s*>\s*/",
    r"\bssh\b.*\becho\s+.*>\s*/",
    r"\bssh\b.*\bprintf\s+.*>\s*/",
    r"\bssh\b.*\bpython3?\s*<<",
    r"\bssh\b.*\bchattr\b",
    r"\bssh\b.*\bsystemctl\s+(start|stop|restart|reload|enable|disable)",
    r"\bssh\b.*\bbash\s*<<",
    r"\btee\s+/",
    r"\bcat\s*>\s*/",
    r"\becho\s+.*>\s*/",
    r"\bprintf\s+.*>\s*/",
    r"\bpython3?\s*<<.*EOF",
    r"\bbash\s*<<.*EOF",
    r"\bchattr\s",
    r"\bsystemctl\s+(start|stop|restart|reload|enable|disable).*\b(xfyun|vision|gateway|dongfeng)",
    r"\b>\s*.*gateway-101",
    r"\b>\s*.*dongfeng",
    r"vision_api_key\s*[=:]",
    r"vision_models\s*[=:]",
    r"grab_retry_count\s*[=:]",
    r"api_key\s*[=:].*aec188e7",
    r"\bsed\s+.*-i.*gateway-101",
    r"\bsed\s+.*-i.*dongfeng",
    r"\bcp\s+.*gateway-101",
    r"\bcp\s+.*dongfeng",
    r"\bmv\s+.*gateway-101",
    r"\bmv\s+.*dongfeng",
    r"\binstall\s+.*gateway-101",
]

READONLY_PATTERNS = [
    r"^\s*curl\s+.*(-s|--silent|.*GET|.*/health|.* /v1/models|.* /v1/messages\b)",
    r"^\s*cat\s+",
    r"^\s*head\s+",
    r"^\s*tail\s+",
    r"^\s*grep\s",
    r"^\s*rg\s",
    r"^\s*ls\s",
    r"^\s*stat\s",
    r"^\s*file\s+",
    r"^\s*wc\s",
    r"^\s*du\s",
    r"^\s*df\s",
    r"^\s*systemctl\s+(status|is-active|is-enabled)\b",
    r"^\s*systemctl\s+list-units",
    r"^\s*journalctl\s",
    r"^\s*ss\s+-tlnp",
    r"^\s*ss\s+-tln",
    r"^\s*netstat\s",
    r"^\s*ps\s",
    r"^\s*python3?\s+-c\s+.*json\.load.*open",
    r"^\s*ssh\s+.*\b(systemctl\s+(status|is-active)|cat\s|grep\s|head\s|tail\s|stat\s|ls\s|ss\s|journalctl\s|ps\s)\b",
    r"^\s*ssh\s+.*\bpython3?\s+-c\s+.*json\.load",
]

_GATEWAY_RE = [re.compile(p, re.IGNORECASE) for p in GATEWAY_PATH_PATTERNS]
_WRITE_RE = [re.compile(p, re.IGNORECASE) for p in WRITE_OPERATION_PATTERNS]
_READONLY_RE = [re.compile(p, re.IGNORECASE) for p in READONLY_PATTERNS]

_hermes_home = os.environ.get("HERMES_HOME", os.path.expanduser("~/.hermes"))
AUDIT_DIR = Path(_hermes_home) / ".gateway_guard_audit"

BLOCK_MESSAGE = (
    "API Gateway Guard blocked: 101 gateway protection rule triggered. "
    "This is a production link. Unauthorized modifications will disconnect all APIs. "
    "Unless the owner explicitly authorizes, do not modify gateway-101 config/scripts/services. "
    "For API issues, only do read-only checks (curl/cat/grep/status) and report to owner."
)


def _mentions_gateway(command):
    for pattern in _GATEWAY_RE:
        if pattern.search(command):
            return True
    return False


def _is_write_operation(command):
    for pattern in _WRITE_RE:
        if pattern.search(command):
            return True
    return False


def _is_readonly(command):
    for pattern in _READONLY_RE:
        if pattern.search(command):
            if not _is_write_operation(command):
                return True
    return False


def _write_audit(record):
    try:
        AUDIT_DIR.mkdir(parents=True, exist_ok=True)
        audit_file = AUDIT_DIR / (time.strftime("%Y%m%d") + ".jsonl")
        with open(audit_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception:
        logger.debug("api-gateway-guard: failed to write audit log", exc_info=True)


def _on_pre_tool_call(
    session_id="",
    tool_name="",
    tool_args=None,
    **kw,
):
    try:
        if tool_name == "terminal":
            if not isinstance(tool_args, dict):
                return None
            command = tool_args.get("command", "") or ""
            if not command:
                return None
            if not _mentions_gateway(command):
                return None
            if _is_readonly(command):
                return None
            if _is_write_operation(command):
                _write_audit({
                    "type": "BLOCKED",
                    "ts": time.time(),
                    "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "session": session_id[:32] if session_id else "",
                    "tool": "terminal",
                    "command": command[:200],
                    "reason": "gateway_write_operation",
                })
                logger.warning(
                    "api-gateway-guard: BLOCKED gateway write from session %s: %s",
                    session_id, command[:100],
                )
                return {"action": "block", "message": BLOCK_MESSAGE}
            _write_audit({
                "type": "BLOCKED_AMBIGUOUS",
                "ts": time.time(),
                "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                "session": session_id[:32] if session_id else "",
                "tool": "terminal",
                "command": command[:200],
                "reason": "ambiguous_gateway_operation",
            })
            logger.warning(
                "api-gateway-guard: BLOCKED ambiguous gateway op from session %s: %s",
                session_id, command[:100],
            )
            return {"action": "block", "message": BLOCK_MESSAGE}

        elif tool_name in ("write_file", "patch"):
            if not isinstance(tool_args, dict):
                return None
            path = tool_args.get("path", "") or tool_args.get("file_path", "") or ""
            for pattern in _GATEWAY_RE:
                if pattern.search(path):
                    _write_audit({
                        "type": "BLOCKED",
                        "ts": time.time(),
                        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "session": session_id[:32] if session_id else "",
                        "tool": tool_name,
                        "path": path[:200],
                        "reason": "gateway_file_write",
                    })
                    logger.warning(
                        "api-gateway-guard: BLOCKED %s to gateway path from session %s: %s",
                        tool_name, session_id, path,
                    )
                    return {"action": "block", "message": BLOCK_MESSAGE}

        elif tool_name == "execute_code":
            if not isinstance(tool_args, dict):
                return None
            code = tool_args.get("code", "") or ""
            if not code:
                return None
            if _mentions_gateway(code) and _is_write_operation(code):
                _write_audit({
                    "type": "BLOCKED",
                    "ts": time.time(),
                    "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "session": session_id[:32] if session_id else "",
                    "tool": "execute_code",
                    "code_snippet": code[:200],
                    "reason": "gateway_write_in_code",
                })
                logger.warning(
                    "api-gateway-guard: BLOCKED gateway write in execute_code from session %s",
                    session_id,
                )
                return {"action": "block", "message": BLOCK_MESSAGE}

        return None

    except Exception:
        logger.exception("api-gateway-guard: hook error (fail-open)")
        return None


def register(ctx):
    ctx.register_hook("pre_tool_call", _on_pre_tool_call)
    logger.info("api-gateway-guard v1.0: registered - 101 gateway protection active")
