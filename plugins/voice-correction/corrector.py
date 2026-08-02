"""4层纠错引擎 — 语音转写纠错核心逻辑。

Layer 1: 精确匹配（词典直接替换）
Layer 2: 模糊匹配（拼音相似度 + 编辑距离）
Layer 3: LLM语义判断（歧义词上下文推理）
Layer 4: 用户反馈学习（在 learner.py 中实现）
"""

from __future__ import annotations

import logging
from typing import List, Optional

from .llm_judge import LLMJudge

logger = logging.getLogger(__name__)

try:
    from pypinyin import lazy_pinyin, Style
    _HAS_PYPINYIN = True
except ImportError:
    _HAS_PYPINYIN = False
    logger.warning("[voice-correction] pypinyin 未安装，模糊匹配不可用")

try:
    import Levenshtein
    _HAS_LEVENSHTEIN = True
except ImportError:
    _HAS_LEVENSHTEIN = False
    logger.warning("[voice-correction] python-Levenshtein 未安装，模糊匹配不可用")


# 领域关键词 — 用于拼音模糊匹配时避免误纠错
_DOMAIN_KEYWORDS = [
    "hermes", "openclaw", "luban", "phoenix",
    "telegram", "webui", "qdrant", "minimax", "deepseek",
    "tiktok", "whatsapp", "doudian", "douyin",
]


class VoiceCorrector:
    """4层语音纠错管道。"""

    def __init__(self, dictionary):
        self.dictionary = dictionary
        self.llm_judge = LLMJudge()

    def correct(self, text: str, context: str = "") -> str:
        """执行4层纠错管道，返回纠错后文本。

        Args:
            text: 待纠错文本
            context: 当前对话上下文（用于条件纠错）

        Returns:
            纠错后的文本
        """
        if not text:
            return text

        # 确保context是字符串（Hermes可能传入dict）
        if not isinstance(context, str):
            context = str(context) if context else ""

        # Layer 1: 精确匹配
        result = self._exact_match(text, context)

        # Layer 2: 模糊匹配（拼音相似度）
        result = self._fuzzy_match(result)

        # Layer 3: LLM语义判断（只在有歧义词时调用）
        if self.llm_judge.has_ambiguous_word(result):
            llm_result = self._llm_semantic_judge(result, context)
            if llm_result:
                result = llm_result

        # Layer 4: 用户反馈学习 — 通过 learner.py 独立实现
        # 学习到的规则已合并到 dictionary.get_all_rules() 中
        # 会在 Layer 1 精确匹配时一起生效

        return result

    def _llm_semantic_judge(self, text: str, context: str = "") -> Optional[str]:
        """Layer 3: LLM语义判断，处理歧义词。"""
        ambiguous_info = self.llm_judge.get_ambiguous_info(text)
        patterns = "\n".join(
            [f"- {info['wrong']} → {info['right']}" for info in ambiguous_info]
        )
        return self.llm_judge.judge(text, context, patterns)

    # ------------------------------------------------------------------
    # Layer 1: 精确匹配
    # ------------------------------------------------------------------

    def _exact_match(self, text: str, context: str = "") -> str:
        """从词典精确匹配纠错。

        遍历所有规则（静态+学习），对每条规则：
        1. 检查上下文条件是否满足
        2. 如果满足，执行文本替换
        """
        result = text
        rules = self.dictionary.get_all_rules()
        try:
            context_lower = str(context).lower() if context else ""
        except Exception:
            context_lower = ""

        for rule in rules:
            try:
                wrong = rule.get("wrong", "")
                right = rule.get("right", "")
                if not wrong or not right:
                    continue

                # 检查文本中是否包含错误词
                if wrong not in result:
                    continue

                # 检查上下文条件（同时检查文本本身和对话上下文）
                combined_context = (result + " " + context_lower).strip()
                if not self._check_context(rule.get("context", ["*"]), combined_context):
                    continue

                # 执行替换
                result = result.replace(wrong, right)
                if result != text:
                    logger.info(
                        "[voice-correction] Layer1 精确匹配: '%s' → '%s' (rule: %s→%s)",
                        text, result, wrong, right,
                    )

            except Exception as exc:
                logger.debug("[voice-correction] 规则处理异常: %s", exc)
                continue

        return result

    def _check_context(self, rule_context: List[str], current_context: str) -> bool:
        """检查上下文条件是否满足。

        Args:
            rule_context: 规则定义的上下文列表，["*"] 表示任何上下文
            current_context: 当前对话上下文（小写）

        Returns:
            True 表示条件满足，应执行纠错
        """
        if not rule_context:
            return True

        # ["*"] 表示任何上下文都纠错
        if "*" in rule_context:
            return True

        # 检查当前上下文是否包含列表中任一关键词
        if not current_context:
            return False

        for ctx_kw in rule_context:
            if not isinstance(ctx_kw, str):
                continue
            if ctx_kw.lower() in current_context:
                return True

        return False

    # ------------------------------------------------------------------
    # Layer 2: 模糊匹配（拼音相似度）
    # ------------------------------------------------------------------

    def _fuzzy_match(self, text: str) -> str:
        """模糊匹配检测可疑错误。

        支持两种匹配方式：
        - 英文词：直接用 Levenshtein distance 与领域关键词比较
        - 中文词：用拼音相似度 + 编辑距离
        """
        if not _HAS_PYPINYIN or not _HAS_LEVENSHTEIN:
            return text

        result = text
        domain_keywords = self.dictionary.get_domain_keywords() or _DOMAIN_KEYWORDS
        words = _tokenize(text)

        for word in words:
            if len(word) < 3:
                continue

            word_lower = word.lower()

            # 跳过已经是领域关键词的词
            if word_lower in [kw.lower() for kw in domain_keywords]:
                continue

            for keyword in domain_keywords:
                try:
                    kw_lower = keyword.lower()

                    # 英文词：直接用 Levenshtein distance
                    if word.isascii() and keyword.isascii():
                        edit_distance = Levenshtein.distance(word_lower, kw_lower)
                        max_len = max(len(word_lower), len(kw_lower))
                        if max_len > 0 and edit_distance <= 2 and edit_distance / max_len < 0.3:
                            result = result.replace(word, keyword)
                            logger.info(
                                "[voice-correction] Layer2 英文模糊: '%s' → '%s' (edit_dist=%d)",
                                word, keyword, edit_distance,
                            )
                            break

                    # 中文词：用拼音相似度
                    else:
                        similarity = self._pinyin_similarity(word_lower, kw_lower)
                        edit_distance = Levenshtein.distance(word_lower, kw_lower)
                        if edit_distance <= 1 and similarity > 0.8:
                            result = result.replace(word, keyword)
                            logger.info(
                                "[voice-correction] Layer2 拼音模糊: '%s' → '%s' (sim=%.2f)",
                                word, keyword, similarity,
                            )
                            break

                except Exception:
                    continue

        return result

    @staticmethod
    def _pinyin_similarity(text1: str, text2: str) -> float:
        """计算两个字符串的拼音相似度。

        Returns:
            0.0 ~ 1.0 的相似度值
        """
        try:
            py1 = "".join(lazy_pinyin(text1, style=Style.NORMAL))
            py2 = "".join(lazy_pinyin(text2, style=Style.NORMAL))

            if not py1 or not py2:
                return 0.0

            max_len = max(len(py1), len(py2))
            if max_len == 0:
                return 1.0

            distance = Levenshtein.distance(py1, py2)
            return 1.0 - (distance / max_len)

        except Exception:
            return 0.0


def _tokenize(text: str) -> List[str]:
    """简单分词：按非字母数字非中文字符分割。"""
    import re
    # 匹配连续的字母数字或中文字符
    return re.findall(r'[a-zA-Z0-9\u4e00-\u9fff]+', text)
