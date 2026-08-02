"""TokenJuice Compress Plugin — auto-compress verbose tool output.

Hooks transform_tool_result to compress terminal/read_file/search_files/etc.
output with TokenJuice reduce before it enters LLM context.

Skip list: tools that already produce concise or important output.
Threshold: only compress output >= 1000 chars (no benefit on short text).
"""

import json
import logging
import subprocess
import os
import sys
import tempfile

logger = logging.getLogger(__name__)

# Tools whose output is already concise or critical — skip compression.
SKIP_TOOLS = {
    "browser_click", "browser_type", "browser_press", "browser_back", "browser_scroll",
    "browser_vision", "text_to_speech", "vision_analyze", "clarify", "memory",
    "skill_view", "skills_list", "todo", "web_search", "browser_snapshot",
    "cronjob", "delegate_task", "skill_manage", "memos_search", "memos_get",
    "memos_skill_list", "memos_skill_get", "memos_environment", "memos_timeline",
    "execute_code",  # execute_code output is already processed
}

# Only compress output longer than this threshold (chars).
MIN_LENGTH = 1000

# Maximum compression time per tool result (seconds).
MAX_TIMEOUT = 5


def _find_tokenjuice() -> str:
    """Find tokenjuice binary on the system."""
    # On Windows, check common npm locations
    if sys.platform == "win32":
        candidates = [
            os.path.join(os.environ.get("APPDATA", ""), "npm", "tokenjuice.cmd"),
            os.path.join(os.environ.get("APPDATA", ""), "Roaming", "npm", "tokenjuice.cmd"),
        ]
        # Also check E:\NodePackages which is a common custom location
        try:
            where_r = subprocess.run(
                ["where", "tokenjuice"], capture_output=True, text=True, timeout=3
            )
            if where_r.returncode == 0 and where_r.stdout.strip():
                # First line is the .cmd file
                return where_r.stdout.strip().split("\n")[0].strip()
        except Exception:
            pass
        for c in candidates:
            if os.path.isfile(c):
                return c
    # On Linux/Mac, just use "tokenjuice" from PATH
    return "tokenjuice"


_TJ_BIN = None


def _compress_with_tokenjuice(text: str) -> str | None:
    """Compress text via TokenJuice reduce. Returns compressed text or None."""
    global _TJ_BIN
    if _TJ_BIN is None:
        _TJ_BIN = _find_tokenjuice()

    try:
        # Write to temp file (tokenjuice reduce needs a file path or stdin)
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        ) as f:
            f.write(text)
            tmp_path = f.name

        try:
            cmd = [_TJ_BIN, "reduce", tmp_path, "--source", "hermes"]
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=MAX_TIMEOUT,
            )
            if proc.returncode != 0 or not proc.stdout:
                return None

            compressed = proc.stdout
            # Only return if actually shorter
            if len(compressed) < len(text) * 0.9:  # at least 10% savings
                return compressed
            return None
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

    except (subprocess.TimeoutExpired, FileNotFoundError, OSError) as e:
        logger.debug("TokenJuice unavailable or timed out: %s", e)
        return None


def _on_transform_tool_result(
    *,
    tool_name: str = "",
    args: dict | None = None,
    result: str | None = None,
    task_id: str = "",
    session_id: str = "",
    tool_call_id: str = "",
    duration_ms: int = 0,
    **kwargs,
) -> str | None:
    """transform_tool_result callback: compress verbose output before LLM context."""
    # Skip tools in the skip list
    if tool_name in SKIP_TOOLS:
        return None  # None = no transformation, keep original

    # Skip if result is too short
    if not result or len(result) < MIN_LENGTH:
        return None

    # Try TokenJuice compression
    compressed = _compress_with_tokenjuice(result)
    if compressed is not None:
        savings_pct = 100 * (1 - len(compressed) / len(result))
        logger.info(
            "TokenJuice compressed %s: %d -> %d chars (%.0f%% saved)",
            tool_name, len(result), len(compressed), savings_pct,
        )
        return compressed  # Return string = replace the original result

    # No compression possible — return None to keep original
    return None


def register(ctx) -> None:
    """Plugin registration: wire transform_tool_result hook."""
    ctx.register_hook("transform_tool_result", _on_transform_tool_result)
    logger.info("TokenJuice compress plugin registered (threshold=%d chars)", MIN_LENGTH)
