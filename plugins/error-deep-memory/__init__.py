"""error-deep-memory plugin — 错误闭环系统 for Hermes Agent.

借鉴 OpenClaw 梦境反思的 after_tool_call 错误闭环（openclaw-dream-deep-dive.md 第 2.5 节），
实现"工具报错自动捕获 → 下次AI干活前提醒 → 会话结束反思时写进教训本 → 反思成功后清空"的闭环。

3 个钩子闭环：
1. post_tool_call — 捕获工具结果中的错误信号，归一化签名后去重存入 session 状态
2. pre_llm_call — 注入 <error-detected> 提醒块到 LLM context
3. on_session_end — 把错误清单追加到 ~/.hermes/.learnings/ERRORS.md，反思成功后清空

与 OpenClaw 的对应关系：
- after_tool_call  →  post_tool_call      （捕获错误信号）
- before_prompt_build → pre_llm_call      （注入提醒块）
- reflection 后 delete  →  on_session_end （归档+清空）

注意：本插件只实现"工具报错自动捕获"闭环，不实现 SKILL.md 描述的三层防御+SQLite+
用户纠正检测（那是另一个大任务）。本插件是轻量级内存状态版，gateway 重启即丢。
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from . import error_loop

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# post_tool_call hook: 捕获工具错误信号（OpenClaw after_tool_call 同款）
# ---------------------------------------------------------------------------


def _on_post_tool_call(
    tool_name: str = "",
    args: Optional[Dict[str, Any]] = None,
    result: Any = None,
    task_id: str = "",
    session_id: str = "",
    tool_call_id: str = "",
    error: Any = None,
    **_: Any,
) -> None:
    """工具调用后捕获错误信号。

    两种错误来源（OpenClaw 同款）：
    - event.error（工具直接报错）→ source: "tool_error"
    - event.result 文本里包含错误关键词 → source: "tool_output"

    所有异常静默捕获——plugin 崩溃不能影响 gateway。
    """
    try:
        sid = session_id or task_id or "default"

        # 来源 1：工具直接报错（error 字段非空）
        if error is not None:
            err_text = error if isinstance(error, str) else str(error)
            if err_text and err_text.strip():
                error_loop.add_error_signal(
                    session_id=sid,
                    tool_name=tool_name or "unknown",
                    raw_text=err_text,
                    source="tool_error",
                )
                return

        # 来源 2：result 文本里包含错误关键词
        result_text = _extract_result_text(result)
        if not result_text:
            return

        hit, _kw = error_loop.contains_error_signal(result_text)
        if not hit:
            return

        # 区分硬错误和软错误（软错误只是输出里提到 error 字样，如 grep 命中）
        source = "tool_error" if error_loop.is_hard_error(result_text) else "tool_output"
        error_loop.add_error_signal(
            session_id=sid,
            tool_name=tool_name or "unknown",
            raw_text=result_text,
            source=source,
        )
    except Exception as exc:
        # 静默捕获，不影响 gateway
        logger.error("[error-deep-memory] post_tool_call 异常: %s", exc)


def _extract_result_text(result: Any) -> str:
    """从 result 中提取纯文本（兼容 str/dict/list）。

    Hermes 工具返回值可能是：
    - str（最常见）
    - dict（如 {"output": "...", "error": "..."}）
    - list（如 [{"type": "text", "text": "..."}]）
    """
    if result is None:
        return ""
    if isinstance(result, str):
        return result
    if isinstance(result, dict):
        # 优先取常见字段
        for key in ("error", "output", "result", "message", "content", "stderr", "stdout"):
            val = result.get(key)
            if isinstance(val, str) and val:
                # error 字段单独处理（已是硬错误）
                if key == "error":
                    return f"error: {val}"
                return val
        # 兜底：JSON 序列化
        import json
        try:
            return json.dumps(result, ensure_ascii=False)
        except Exception:
            return str(result)
    if isinstance(result, list):
        parts = []
        for item in result:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                t = item.get("text") or item.get("content")
                if isinstance(t, str):
                    parts.append(t)
        return "\n".join(parts)
    return str(result)


# ---------------------------------------------------------------------------
# pre_llm_call hook: 注入 <error-detected> 提醒块（OpenClaw before_prompt_build 同款）
# ---------------------------------------------------------------------------


def _on_pre_llm_call(
    session_id: str = "",
    user_message: str = "",
    conversation_history: list = None,
    is_first_turn: bool = False,
    model: str = "",
    platform: str = "",
    sender_id: str = "",
    metadata: dict = None,
    **_: Any,
) -> Optional[Dict[str, Any]]:
    """LLM 调用前注入错误提醒块。

    如果当前 session 有错误信号，返回 {"context": "<error-detected>...</error-detected>"}。
    无错误信号或节流窗口内返回 None。
    """
    try:
        sid = session_id or "default"
        block = error_loop.build_injection_block(sid)
        if block:
            return {"context": block}
        return None
    except Exception as exc:
        # 静默捕获，不影响 gateway
        logger.error("[error-deep-memory] pre_llm_call 异常: %s", exc)
        return None


# ---------------------------------------------------------------------------
# on_session_end hook: 反思归档 + 清空（OpenClaw reflection 后 delete 同款）
# ---------------------------------------------------------------------------


def _on_session_end(
    session_id: str = "",
    completed: bool = True,
    interrupted: bool = False,
    **_: Any,
) -> None:
    """会话结束时把错误清单追加到 ERRORS.md，反思成功后清空。

    OpenClaw: reflection 成功后 reflectionErrorStateBySession.delete(sessionKey)
    """
    try:
        sid = session_id or "default"
        archived = error_loop.archive_session_errors(
            session_id=sid,
            completed=completed,
            interrupted=interrupted,
        )
        if archived > 0:
            logger.info(
                "[error-deep-memory] 会话结束归档 %d 条错误信号 sid=%s",
                archived, sid,
            )
    except Exception as exc:
        # 静默捕获，不影响 gateway
        logger.error("[error-deep-memory] on_session_end 异常: %s", exc)


# ---------------------------------------------------------------------------
# Slash 命令: /error-loop
# ---------------------------------------------------------------------------


_HELP_TEXT = """\
/error-loop — 错误闭环管理

Subcommands:
  status                当前会话的错误信号统计
  list                  列出当前会话的所有错误签名
  clear                 手动清空当前会话的错误状态（反思归档）
  test                  注入一个测试错误信号（验证闭环用）
  help                  显示本帮助

闭环流程：
  1. post_tool_call 捕获工具报错 → 归一化签名 → 去重存入 session 状态
  2. pre_llm_call 注入 <error-detected> 提醒块到 LLM context
  3. on_session_end 把错误清单追加到 ~/.hermes/.learnings/ERRORS.md，清空状态

参考: openclaw-dream-deep-dive.md 第 2.5 节
"""


def _handle_slash(raw_args: str) -> Optional[str]:
    """处理 /error-loop slash 命令。"""
    argv = raw_args.strip().split(maxsplit=1)
    if not argv or argv[0] in ("help", "-h", "--help"):
        return _HELP_TEXT

    sub = argv[0]
    # 当前无法从 slash 上下文拿到 session_id，用 default
    # （Hermes 的 slash 命令目前不传 session_id，这是个已知限制）
    sid = "default"

    if sub == "status":
        return error_loop.get_status_text(sid)
    elif sub == "list":
        return error_loop.get_list_text(sid)
    elif sub == "clear":
        n = error_loop.clear_session(sid)
        return f"[error-loop] 已清空 {n} 条错误信号"
    elif sub == "test":
        return error_loop.trigger_test_error(sid)
    return f"未知子命令: {sub}\n\n{_HELP_TEXT}"


# ---------------------------------------------------------------------------
# Plugin registration
# ---------------------------------------------------------------------------


def register(ctx) -> None:
    """注册所有 hook 和 slash 命令。"""
    ctx.register_hook("post_tool_call", _on_post_tool_call)
    ctx.register_hook("pre_llm_call", _on_pre_llm_call)
    ctx.register_hook("on_session_end", _on_session_end)
    ctx.register_command(
        "error-loop",
        handler=_handle_slash,
        description="错误闭环管理 — 工具报错自动捕获+签名归一化+注入提醒+反思归档",
    )
    logger.info(
        "[error-deep-memory] plugin已注册 (post_tool_call + pre_llm_call + on_session_end, /error-loop)"
    )
