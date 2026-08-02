"""voice-correction plugin — 语音输入纠错系统 for Hermes Agent.

注册 pre_llm_call hook，在语音输入发送到 LLM 之前执行4层纠错：

1. 精确匹配（静态词典 + 学习词典）
2. 模糊匹配（拼音相似度 + 编辑距离）
3. 上下文推理（Phase 2 预留）
4. 用户反馈学习（通过 learner 模块）
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from .dictionary import VoiceDictionary
from .corrector import VoiceCorrector
from .learner import VoiceLearner

logger = logging.getLogger(__name__)

# 模块级单例（延迟初始化）
_dictionary: Optional[VoiceDictionary] = None
_corrector: Optional[VoiceCorrector] = None
_learner: Optional[VoiceLearner] = None


def _get_corrector() -> VoiceCorrector:
    """延迟初始化纠错器。"""
    global _dictionary, _corrector, _learner
    if _corrector is None:
        try:
            _dictionary = VoiceDictionary()
            _corrector = VoiceCorrector(_dictionary)
            _learner = VoiceLearner(_dictionary)
            logger.info("[voice-correction] 纠错引擎初始化完成")
        except Exception as exc:
            logger.error("[voice-correction] 初始化失败: %s", exc)
            raise
    return _corrector


def _get_learner() -> VoiceLearner:
    """延迟初始化学习模块。"""
    _get_corrector()  # 确保已初始化
    return _learner


# ---------------------------------------------------------------------------
# pre_llm_call hook: 语音输入纠错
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
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """pre_llm_call hook: 对所有消息执行语音纠错。

    纠错后如果文本有变化，返回 {"user_message": corrected_text}。
    无变化时返回 None。
    """
    if not user_message:
        return None

    # 确保user_message是字符串（Hermes有时传dict）
    if not isinstance(user_message, str):
        user_message = str(user_message)

    try:
        corrector = _get_corrector()
        learner = _get_learner()

        # 检测用户是否在纠正之前的纠错
        if learner.detect_correction_intent(user_message):
            logger.info(
                "[voice-correction] 检测到纠正意图，跳过纠错: %s",
                user_message[:50],
            )
            # Phase 2: 可以在此触发 learn_from_correction
            return None

        # 提取上下文
        context = ""
        if conversation_history:
            # 从最近的消息中提取上下文关键词
            recent = conversation_history[-3:] if len(conversation_history) > 3 else conversation_history
            parts = []
            for msg in recent:
                try:
                    if isinstance(msg, dict):
                        c = msg.get("content", "")
                        # content本身可能是dict/list（如tool结果）
                        if isinstance(c, (dict, list)):
                            parts.append(str(c))
                        elif isinstance(c, str):
                            parts.append(c)
                        else:
                            parts.append(str(c))
                    elif isinstance(msg, str):
                        parts.append(msg)
                    else:
                        parts.append(str(msg))
                except Exception:
                    continue
            context = " ".join(parts)

        # 执行纠错
        corrected = corrector.correct(user_message, context)

        if corrected != user_message:
            logger.info(
                "[voice-correction] 纠错生效 [%s]: '%s' → '%s'",
                session_id, user_message, corrected,
            )
            return {"user_message": corrected}

        return None

    except Exception as exc:
        # plugin 崩溃不能影响 gateway — 静默捕获
        import traceback
        logger.error("[voice-correction] pre_llm_call 异常: %s\n%s", exc, traceback.format_exc())
        return None


# ---------------------------------------------------------------------------
# Plugin registration
# ---------------------------------------------------------------------------


def register(ctx) -> None:
    """注册 hook 和命令。"""
    ctx.register_hook("pre_llm_call", _on_pre_llm_call)
    logger.info("[voice-correction] plugin已注册 (pre_llm_call hook)")
