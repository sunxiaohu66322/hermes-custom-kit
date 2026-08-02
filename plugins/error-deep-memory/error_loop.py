"""error_loop.py — 错误闭环核心算法（OpenClaw 风格）。

借鉴 OpenClaw 梦境反思的 after_tool_call 错误闭环（见 openclaw-dream-deep-dive.md 第 2.5 节）：
1. 工具一报错就捕获 → 签名归一化 → Set 去重
2. 下次 LLM 推理前注入 <error-detected> 提醒
3. 会话结束反思时把错误清单写进 ERRORS.md，反思成功后清空

状态按 session_id 隔离，gateway 重启会丢——这 OK，OpenClaw 也是这样。
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 常量（抄 OpenClaw 默认值）
# ---------------------------------------------------------------------------

DEFAULT_REFLECTION_SESSION_TTL_MS = 30 * 60 * 1000  # 30 分钟 TTL
MAX_SIGNALS_PER_SESSION = 30                         # 单会话最多 30 条，超了 FIFO 删
SIGNATURE_HASH_PREFIX_LEN = 16                       # sha256 取前 16 字符
SIGNATURE_TEXT_MAX_LEN = 240                         # 签名文本截断长度

# 错误关键词（containsErrorSignal 匹配）
# 命中任一关键词即判定为工具输出含错误信号
_ERROR_KEYWORDS = (
    "error:",
    "exception:",
    "traceback",
    "command not found",
    "命令未找到",
    "错误:",
    "no such file or directory",
    "permission denied",
    "fatal:",
    "failed to",
    "调用失败",
)

# 真正算"工具直接报错"的关键词（source: tool_error）
_HARD_ERROR_KEYWORDS = (
    "error:",
    "exception:",
    "traceback",
    "fatal:",
    "调用失败",
)

# 反思文件路径：会话结束时把错误清单追加到这里
# 主人/AI 可以翻这个文件回顾"最近哪些工具老报错"
ERRORS_MD_PATH = Path.home() / ".hermes" / ".learnings" / "ERRORS.md"


# ---------------------------------------------------------------------------
# 数据结构
# ---------------------------------------------------------------------------


@dataclass
class ErrorSignal:
    """单个错误信号（捕获到的工具报错）。"""

    signature_hash: str          # 归一化签名后的 sha256 前 16 字符
    signature_text: str          # 归一化签名文本（前 240 字符，脱敏后）
    source: str                  # "tool_error" 或 "tool_output"
    tool_name: str               # 哪个工具报的
    raw_excerpt: str             # 原始错误文本摘要（前 200 字符，用于人读）
    captured_at: float           # time.time() 时间戳
    first_seen_at: float         # 同一签名首次出现时间（用于 TTL 判断）
    hit_count: int = 1           # 同一签名命中次数（去重后累加）


@dataclass
class SessionErrorState:
    """单会话的错误状态（按 session_id 隔离）。"""

    # 用 OrderedDict 实现 FIFO：key=signature_hash, value=ErrorSignal
    signals: "OrderedDict[str, ErrorSignal]" = field(default_factory=OrderedDict)
    # 单独的 Set 用于 O(1) 去重判断（其实 OrderedDict.keys() 已能判断，但 Set 更直白）
    signature_set: set = field(default_factory=set)
    # 该 session 首次捕获时间，用于 TTL 判断
    session_first_seen: float = 0.0
    # 上次注入提醒的时间，避免每次 LLM 调用都注入（5 秒节流）
    last_injected_at: float = 0.0
    # 该 session 是否已反思过（避免重复反思）
    reflected: bool = False


# ---------------------------------------------------------------------------
# 模块级状态（gateway 进程内共享，重启即丢）
# ---------------------------------------------------------------------------

_lock = threading.RLock()
_error_state_by_session: Dict[str, SessionErrorState] = {}


# ---------------------------------------------------------------------------
# 签名归一化算法（直接抄 OpenClaw normalizeErrorSignature 的 Python 版）
# ---------------------------------------------------------------------------

# Windows 路径：C:\foo\bar 或 c:/foo/bar
_WIN_PATH_RE = re.compile(r"[a-z]:\\[^ \n]+", re.IGNORECASE)
# Unix 路径：/foo/bar（但不能吞掉单独的斜杠，所以要求 / 后跟非空白）
_UNIX_PATH_RE = re.compile(r"/[^ \n]+")
# 内存地址：0x7ffd1234
_HEX_RE = re.compile(r"\b0x[0-9a-f]+\b", re.IGNORECASE)
# 数字（含负数？OpenClaw 原版只匹配纯数字，不匹配负号）
_NUM_RE = re.compile(r"\b\d+\b")
# 多空白合一
_WS_RE = re.compile(r"\s+")


def _redact_secrets(text: str) -> str:
    """简单脱敏：把 sk-/token=/api_key= 后面的值换成 <secret>。

    OpenClaw 原版用 redactSecrets 函数，这里做最简实现——只防 token 泄漏到签名里。
    """
    # sk-xxx / Bearer xxx / token=xxx / api_key=xxx
    text = re.sub(r"sk-[A-Za-z0-9_\-]+", "sk-<secret>", text)
    text = re.sub(r"(?i)bearer\s+[A-Za-z0-9_\-\.]+", "Bearer <secret>", text)
    text = re.sub(r"(?i)(token|api_key|apikey|password|passwd|secret)[=:]\s*\S+", r"\1=<secret>", text)
    return text


def normalize_error_signature(text: str) -> str:
    """错误签名归一化（OpenClaw normalizeErrorSignature 的 Python 版）。

    归一化步骤：脱敏 → 转小写 → Windows 路径归一 → Unix 路径归一 →
    内存地址归一 → 数字归一 → 空白合一 → 截断 240 字符。
    这样"路径不同但错误本质相同"的工具报错会被归并成同一个签名。
    """
    if not text:
        return ""
    text = _redact_secrets(text).lower()
    text = _WIN_PATH_RE.sub("<path>", text)
    text = _UNIX_PATH_RE.sub("<path>", text)
    text = _HEX_RE.sub("<hex>", text)
    text = _NUM_RE.sub("<n>", text)
    text = _WS_RE.sub(" ", text).strip()
    return text[:SIGNATURE_TEXT_MAX_LEN]


def signature_hash(signature_text: str) -> str:
    """对归一化签名取 sha256 前 16 字符做指纹（OpenClaw 同款）。"""
    return hashlib.sha256(signature_text.encode("utf-8")).hexdigest()[:SIGNATURE_HASH_PREFIX_LEN]


# ---------------------------------------------------------------------------
# 错误关键词匹配（containsErrorSignal）
# ---------------------------------------------------------------------------


def contains_error_signal(text: str) -> Tuple[bool, str]:
    """检测文本是否包含错误信号，返回 (是否命中, 命中的关键词)。

    OpenClaw 原版匹配 error:|exception:|traceback|命令未找到|错误: 等。
    """
    if not text:
        return False, ""
    text_lower = text.lower()
    for kw in _ERROR_KEYWORDS:
        if kw in text_lower:
            return True, kw
    return False, ""


def is_hard_error(text: str) -> bool:
    """检测是否为"工具直接报错"（source: tool_error）。

    用于区分：
    - tool_error：工具返回的 result.error 字段，或文本里含 error:/exception:/traceback
    - tool_output：工具输出文本里只是"提到"错误关键词（如 grep 命中 error 字样）
    """
    if not text:
        return False
    text_lower = text.lower()
    return any(kw in text_lower for kw in _HARD_ERROR_KEYWORDS)


# ---------------------------------------------------------------------------
# 状态管理（捕获/去重/查询/清空）
# ---------------------------------------------------------------------------


def _now_ms() -> float:
    """当前时间戳（秒，浮点）。"""
    return time.time()


def _is_expired(state: SessionErrorState, ttl_ms: int = DEFAULT_REFLECTION_SESSION_TTL_MS) -> bool:
    """判断 session 状态是否过期（30 分钟 TTL）。"""
    if state.session_first_seen == 0.0:
        return True
    elapsed_ms = (_now_ms() - state.session_first_seen) * 1000
    return elapsed_ms > ttl_ms


def add_error_signal(
    session_id: str,
    tool_name: str,
    raw_text: str,
    source: str,
) -> Optional[ErrorSignal]:
    """捕获一个错误信号，归一化签名后去重存入 session 状态。

    返回新增的 ErrorSignal（如果是重复签名则返回 None 但 hit_count+1）。
    这是 OpenClaw addReflectionErrorSignal 的 Python 版：
    - signatureSet.has(hash) → 直接 return（默认开启 dedupeErrorSignals）
    - 单会话最多 30 条，超了从头删（FIFO）
    """
    sid = session_id or "default"
    sig_text = normalize_error_signature(raw_text)
    if not sig_text:
        return None
    sig_hash = signature_hash(sig_text)

    with _lock:
        state = _error_state_by_session.get(sid)
        if state is None:
            state = SessionErrorState()
            _error_state_by_session[sid] = state

        # TTL 过期则重置（OpenClaw DEFAULT_REFLECTION_SESSION_TTL_MS）
        if _is_expired(state):
            state.signals.clear()
            state.signature_set.clear()
            state.session_first_seen = _now_ms()
            state.reflected = False

        if state.session_first_seen == 0.0:
            state.session_first_seen = _now_ms()

        # 去重：同一签名已存在 → hit_count+1，不新增
        if sig_hash in state.signature_set:
            existing = state.signals[sig_hash]
            existing.hit_count += 1
            existing.captured_at = _now_ms()
            logger.debug(
                "[error-loop] 重复错误签名命中 sid=%s tool=%s hash=%s hits=%d",
                sid, tool_name, sig_hash, existing.hit_count,
            )
            return None

        # 新增
        now = _now_ms()
        signal = ErrorSignal(
            signature_hash=sig_hash,
            signature_text=sig_text,
            source=source,
            tool_name=tool_name,
            raw_excerpt=(raw_text or "")[:200],
            captured_at=now,
            first_seen_at=now,
        )
        state.signals[sig_hash] = signal
        state.signature_set.add(sig_hash)

        # FIFO：超 30 条从头删（OpenClaw 同款逻辑）
        while len(state.signals) > MAX_SIGNALS_PER_SESSION:
            oldest_hash, _ = state.signals.popitem(last=False)
            state.signature_set.discard(oldest_hash)

        logger.info(
            "[error-loop] 捕获错误信号 sid=%s tool=%s source=%s hash=%s sig=%s",
            sid, tool_name, source, sig_hash, sig_text[:80],
        )
        return signal


def get_session_signals(session_id: str) -> List[ErrorSignal]:
    """获取 session 的所有错误信号（按捕获顺序）。"""
    sid = session_id or "default"
    with _lock:
        state = _error_state_by_session.get(sid)
        if state is None:
            return []
        return list(state.signals.values())


def clear_session(session_id: str) -> int:
    """清空 session 的错误状态（反思成功后调用），返回清掉的数量。

    OpenClaw: reflectionErrorStateBySession.delete(sessionKey)
    """
    sid = session_id or "default"
    with _lock:
        state = _error_state_by_session.pop(sid, None)
        if state is None:
            return 0
        return len(state.signals)


def mark_reflected(session_id: str) -> None:
    """标记 session 已反思过（避免重复反思）。"""
    sid = session_id or "default"
    with _lock:
        state = _error_state_by_session.get(sid)
        if state is not None:
            state.reflected = True


# ---------------------------------------------------------------------------
# 注入提醒文本生成（OpenClaw before_prompt_build 同款）
# ---------------------------------------------------------------------------


def build_injection_block(session_id: str, max_signals: int = 5) -> str:
    """生成 <error-detected> 注入块，塞进 pre_llm_call 的 context。

    OpenClaw 原版：注入 <error-detected> 块，提示"考虑写进 .learnings/ERRORS.md"。
    5 秒节流避免每次 LLM 调用都注入（OpenClaw 是 before_prompt_build 每次都注入，
    但 Hermes 的 pre_llm_call 更频繁，所以加节流）。
    """
    sid = session_id or "default"
    with _lock:
        state = _error_state_by_session.get(sid)
        if state is None or not state.signals:
            return ""
        # 5 秒节流
        now = _now_ms()
        if now - state.last_injected_at < 5.0:
            return ""
        state.last_injected_at = now
        signals_snapshot = list(state.signals.values())[-max_signals:]

    if not signals_snapshot:
        return ""

    lines = [
        "<error-detected>",
        f"本次会话检测到 {len(state.signals)} 个工具错误信号，最近 {len(signals_snapshot)} 条：",
    ]
    for i, sig in enumerate(signals_snapshot, 1):
        hit_info = f" (×{sig.hit_count})" if sig.hit_count > 1 else ""
        lines.append(
            f"{i}. [tool={sig.tool_name} src={sig.source}{hit_info}] {sig.signature_text[:120]}"
        )
    lines.append("")
    lines.append(
        "请在「Lessons & pitfalls」章节消化这些错误，"
        f"考虑写进 {ERRORS_MD_PATH}。会话结束反思时会自动归档。"
    )
    lines.append("</error-detected>")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 反思归档（on_session_end 调用）
# ---------------------------------------------------------------------------


def archive_session_errors(session_id: str, completed: bool, interrupted: bool) -> int:
    """把 session 的错误清单追加到 ERRORS.md，归档后清空状态。

    返回归档的错误条数。如果 session 无错误信号或已反思过，返回 0。
    """
    sid = session_id or "default"
    with _lock:
        state = _error_state_by_session.get(sid)
        if state is None or not state.signals:
            return 0
        if state.reflected:
            # 已反思过，不再重复写
            return 0
        signals_snapshot = list(state.signals.values())

    # 写入 ERRORS.md（追加模式，按日期分块）
    try:
        ERRORS_MD_PATH.parent.mkdir(parents=True, exist_ok=True)
        from datetime import datetime
        ts_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        lines = [
            "",
            f"## {ts_str} session={sid} completed={completed} interrupted={interrupted}",
            f"捕获到 {len(signals_snapshot)} 个工具错误信号：",
            "",
        ]
        for i, sig in enumerate(signals_snapshot, 1):
            hit_info = f" (×{sig.hit_count})" if sig.hit_count > 1 else ""
            lines.append(
                f"{i}. **[tool={sig.tool_name} src={sig.source}{hit_info}]**"
            )
            lines.append(f"   - 签名: `{sig.signature_text[:200]}`")
            lines.append(f"   - 原文摘要: {sig.raw_excerpt}")
            lines.append(f"   - hash: `{sig.signature_hash}`")
            lines.append("")

        lines.append("---")
        lines.append("")

        with open(ERRORS_MD_PATH, "a", encoding="utf-8") as f:
            f.write("\n".join(lines))

        logger.info(
            "[error-loop] 归档 %d 条错误信号到 %s sid=%s",
            len(signals_snapshot), ERRORS_MD_PATH, sid,
        )
    except Exception as exc:
        logger.error("[error-loop] 归档失败 sid=%s: %s", sid, exc)
        return 0

    # 归档成功后清空状态（OpenClaw: reflectionErrorStateBySession.delete）
    clear_session(sid)
    return len(signals_snapshot)


# ---------------------------------------------------------------------------
# Slash 命令支持：/error-loop status|list|clear|test
# ---------------------------------------------------------------------------


def get_status_text(session_id: str = "default") -> str:
    """生成 /error-loop status 文本。"""
    sid = session_id or "default"
    with _lock:
        state = _error_state_by_session.get(sid)
        if state is None:
            return f"[error-loop] session={sid} 无错误信号"
        count = len(state.signals)
        total_hits = sum(s.hit_count for s in state.signals.values())
        age_s = _now_ms() - state.session_first_seen if state.session_first_seen else 0
        return (
            f"[error-loop] session={sid}\n"
            f"  错误信号数: {count}/{MAX_SIGNALS_PER_SESSION}\n"
            f"  总命中次数: {total_hits}\n"
            f"  首次捕获: {age_s:.0f}秒前\n"
            f"  已反思: {'是' if state.reflected else '否'}\n"
            f"  TTL: {DEFAULT_REFLECTION_SESSION_TTL_MS // 60000}分钟"
        )


def get_list_text(session_id: str = "default") -> str:
    """生成 /error-loop list 文本。"""
    sid = session_id or "default"
    signals = get_session_signals(sid)
    if not signals:
        return f"[error-loop] session={sid} 无错误信号"
    lines = [f"[error-loop] session={sid} 共 {len(signals)} 条错误信号："]
    for i, sig in enumerate(signals, 1):
        hit_info = f" (×{sig.hit_count})" if sig.hit_count > 1 else ""
        lines.append(
            f"  {i}. [tool={sig.tool_name} src={sig.source}{hit_info}] hash={sig.signature_hash}"
        )
        lines.append(f"     sig: {sig.signature_text[:100]}")
    return "\n".join(lines)


def trigger_test_error(session_id: str = "default") -> str:
    """手动触发一个测试错误信号（用于验证闭环）。"""
    test_text = "Error: test error signal from /error-loop test (simulated tool failure)"
    sig = add_error_signal(
        session_id=session_id,
        tool_name="test-tool",
        raw_text=test_text,
        source="tool_error",
    )
    if sig is None:
        return "[error-loop] 测试错误已存在（去重命中），未新增"
    return f"[error-loop] 已注入测试错误信号 hash={sig.signature_hash} sig={sig.signature_text[:80]}"
