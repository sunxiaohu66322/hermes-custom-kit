"""用户反馈学习模块 — 从用户纠正/确认中学习纠错规则。

功能：
- detect_correction_intent: 检测用户是否在纠正之前的纠错
- learn_from_correction: 用户纠正了错误的纠错 → 降低该规则权重
- learn_from_confirmation: 用户无异议 → 提升该规则置信度
"""

from __future__ import annotations

import logging
import re
from typing import Optional

logger = logging.getLogger(__name__)

# 纠正意图触发词模式
_CORRECTION_PATTERNS = [
    r"不对",
    r"错了",
    r"应该是",
    r"我说的是",
    r"不是.{1,10}是",
    r"你听错了",
    r"我说错了",
    r"纠正一下",
    r"更正",
    r"我要说的是",
    r"我的意思是",
]


class VoiceLearner:
    """从用户反馈中学习纠错规则。"""

    def __init__(self, dictionary):
        self.dictionary = dictionary

    def detect_correction_intent(self, message: str) -> bool:
        """检测用户是否在纠正之前的纠错。

        触发词: 不对/错了/应该是/我说的是/不是XX是YY

        Args:
            message: 用户消息

        Returns:
            True 如果检测到纠正意图
        """
        if not message:
            return False

        for pattern in _CORRECTION_PATTERNS:
            if re.search(pattern, message):
                logger.info(
                    "[voice-correction] 检测到纠正意图: pattern='%s', message='%s'",
                    pattern, message[:50],
                )
                return True

        return False

    def learn_from_correction(
        self,
        original: str,
        corrected: str,
        user_correction: str,
        context: str = "",
    ) -> None:
        """从用户纠正中学习。

        例: original="帮我看一下绘画记录", corrected="帮我看一下会话记录",
             user_correction="不对，我是说绘画！"
        → "绘画"在该上下文中不应被纠错，降低权重

        Args:
            original: 原始语音输入
            corrected: 系统纠错后的文本
            user_correction: 用户的纠正消息
            context: 当前对话上下文
        """
        try:
            # 找出被纠错的词：diff original vs corrected
            changed_words = self._find_changed_words(original, corrected)
            if not changed_words:
                logger.debug("[voice-correction] 未找到变化的词")
                return

            for wrong, right in changed_words:
                # 用户认为 original 是对的 → 说明纠错规则有误
                # 检查是否已有学习规则
                existing_idx = self._find_learned_rule(wrong, right)
                if existing_idx is not None:
                    # 降低该规则置信度
                    self.dictionary.update_learned_confidence(existing_idx, -0.15)
                    logger.info(
                        "[voice-correction] 降低规则置信度: '%s'→'%s'", wrong, right
                    )
                else:
                    # 添加新规则：original中的词在该上下文中是正确的
                    ctx_list = [context] if context else ["*"]
                    self.dictionary.add_learned_rule(
                        wrong=right,  # "会话"不应被纠错为"绘画"
                        right=wrong,  # 应保留为"绘画"（用户意图）
                        context=ctx_list,
                        confidence=0.3,  # 低初始置信度
                    )
                    logger.info(
                        "[voice-correction] 学习新规则: '%s'不应被替换 (context=%s)",
                        wrong, ctx_list,
                    )

        except Exception as exc:
            logger.error("[voice-correction] 学习失败: %s", exc)

    def learn_from_confirmation(
        self,
        original: str,
        corrected: str,
        context: str = "",
    ) -> None:
        """从用户确认中学习（用户无异议 = 纠错正确）。

        提升该规则的置信度。

        Args:
            original: 原始语音输入
            corrected: 系统纠错后的文本（用户确认正确）
            context: 当前对话上下文
        """
        try:
            changed_words = self._find_changed_words(original, corrected)
            if not changed_words:
                return

            for wrong, right in changed_words:
                existing_idx = self._find_learned_rule(wrong, right)
                if existing_idx is not None:
                    self.dictionary.update_learned_confidence(existing_idx, 0.1)
                    logger.info(
                        "[voice-correction] 提升规则置信度: '%s'→'%s'", wrong, right
                    )
                else:
                    # 确认静态规则正确 — 可以添加强化学习条目
                    ctx_list = [context] if context else ["*"]
                    self.dictionary.add_learned_rule(
                        wrong=wrong,
                        right=right,
                        context=ctx_list,
                        confidence=0.8,
                    )
                    logger.info(
                        "[voice-correction] 确认规则: '%s'→'%s' (context=%s)",
                        wrong, right, ctx_list,
                    )

        except Exception as exc:
            logger.error("[voice-correction] 确认学习失败: %s", exc)

    # ------------------------------------------------------------------
    # 辅助方法
    # ------------------------------------------------------------------

    @staticmethod
    def _find_changed_words(original: str, corrected: str):
        """找出 original 和 corrected 之间变化的词对。

        Returns:
            list of (wrong_word, right_word) 元组
        """
        # 简单策略：找到不同的子串
        changes = []

        # 逐字符比较，找到变化区间
        if original == corrected:
            return changes

        # 找公共前缀
        prefix_len = 0
        min_len = min(len(original), len(corrected))
        for i in range(min_len):
            if original[i] == corrected[i]:
                prefix_len = i + 1
            else:
                break

        # 找公共后缀
        suffix_len = 0
        for i in range(1, min_len - prefix_len + 1):
            if original[-i] == corrected[-i]:
                suffix_len = i
            else:
                break

        # 提取变化部分
        if suffix_len > 0:
            orig_changed = original[prefix_len:-suffix_len]
            corr_changed = corrected[prefix_len:-suffix_len]
        else:
            orig_changed = original[prefix_len:]
            corr_changed = corrected[prefix_len:]

        if orig_changed and corr_changed:
            changes.append((orig_changed, corr_changed))

        return changes

    def _find_learned_rule(self, wrong: str, right: str) -> Optional[int]:
        """在学习词典中查找匹配的规则索引。"""
        for i, rule in enumerate(self.dictionary.learned_rules):
            if rule.get("wrong") == wrong and rule.get("right") == right:
                return i
        return None
