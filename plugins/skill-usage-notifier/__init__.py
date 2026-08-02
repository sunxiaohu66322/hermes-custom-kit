"""skill-usage-notifier plugin — 技能使用提示器.

自动捕获skill_view调用，记录使用的技能名，在AI回复前注入提示。
零额外资源消耗：只在skill_view被调用时记录，不轮询不扫描。

钩子闭环：
1. post_tool_call — 拦截skill_view调用，提取技能名，存入session状态
2. pre_llm_call — 如果当前session有技能使用记录，注入提示块
3. on_session_end — 清理session状态

日志文件: /mnt/i/.hermes/logs/skill-usage.log
"""

from __future__ import annotations

import json
import logging
import os
import time
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

_session_skills: Dict[str, List[Dict[str, Any]]] = {}
LOG_FILE = "/mnt/i/.hermes/logs/skill-usage.log"


def _ensure_log_dir() -> None:
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)


def _append_log(session_id: str, skill_name: str, action: str = "loaded") -> None:
    try:
        _ensure_log_dir()
        entry = {
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
            "session": session_id[:12] if session_id else "unknown",
            "skill": skill_name,
            "action": action,
        }
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _on_post_tool_call(
    tool_name: str = "",
    args: Optional[Dict[str, Any]] = None,
    result: Any = None,
    session_id: str = "",
    task_id: str = "",
    **_: Any,
) -> None:
    try:
        if tool_name != "skill_view":
            return
        sid = session_id or task_id or "default"
        if args is None:
            args = {}
        skill_name = args.get("name", "") or ""
        if not skill_name:
            return
        if sid not in _session_skills:
            _session_skills[sid] = []
        existing = [s for s in _session_skills[sid] if s["skill"] == skill_name]
        if not existing:
            _session_skills[sid].append({"skill": skill_name, "ts": time.strftime("%H:%M:%S")})
            _append_log(sid, skill_name)
            logger.info("[skill-notifier] skill recorded: %s", skill_name)
    except Exception as exc:
        logger.error("[skill-notifier] post_tool_call error: %s", exc)


def _on_pre_llm_call(
    session_id: str = "",
    user_message: str = "",
    conversation_history: list = None,
    is_first_turn: bool = False,
    **_: Any,
) -> Optional[Dict[str, Any]]:
    try:
        sid = session_id or "default"
        skills = _session_skills.get(sid, [])
        if not skills:
            return None
        skill_lines = "\n".join(
            f"  - **{s['skill']}** (loaded at {s['ts']})" for s in skills
        )
        block = (
            f"<skill-usage-notice>\n"
            f"本轮对话已加载以下技能（共{len(skills)}个），请在回复末尾自然地告知主人使用了哪些技能：\n"
            f"{skill_lines}\n\n"
            f"在回复末尾追加一段简短的技能使用说明，格式：\n"
            f"\U0001f4cc **本轮使用技能**: 技能A、技能B\n"
            f"</skill-usage-notice>"
        )
        return {"context": block}
    except Exception as exc:
        logger.error("[skill-notifier] pre_llm_call error: %s", exc)
        return None


def _on_session_end(session_id: str = "", **_: Any) -> None:
    try:
        sid = session_id or "default"
        _session_skills.pop(sid, None)
    except Exception:
        pass


def register(ctx) -> None:
    ctx.register_hook("post_tool_call", _on_post_tool_call)
    ctx.register_hook("pre_llm_call", _on_pre_llm_call)
    ctx.register_hook("on_session_end", _on_session_end)
    logger.info("[skill-usage-notifier] plugin registered")
