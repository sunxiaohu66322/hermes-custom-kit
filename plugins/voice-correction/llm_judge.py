"""Layer 3: LLM语义判断 — 用讯飞二号做上下文语义纠错判断。

当Layer 1-2规则匹配到潜在错误但存在歧义时，调用LLM判断：
- "帮我看一下筛选记录" → LLM判断"筛选"在hermes上下文中是否应为"session"
- "帮我筛选一下数据" → LLM判断"筛选"是正确的中文词

使用Anthropic Messages API调用讯飞二号（不限流量，<1秒响应）。
"""

import json
import logging
import os
from typing import Optional, Dict, Any

# 加载 .env 文件（如果存在）
try:
    from dotenv import load_dotenv
    _env_path = os.path.join(os.path.expanduser("~"), ".hermes", ".env")
    if os.path.exists(_env_path):
        load_dotenv(_env_path)
except ImportError:
    pass  # dotenv 未安装时跳过

logger = logging.getLogger(__name__)

# 讯飞二号 API 配置 — 从环境变量读取，统一管理
_API_URL = os.environ.get(
    "XFYUN_ANTHROPIC_URL",
    "https://maas-coding-api.cn-huabei-1.xf-yun.com/anthropic",
) + "/v1/messages"
_API_KEY = os.environ.get("XFYUN_API_KEY", "")
_MODEL = "astron-code-latest"

# 歧义词列表 — 这些词在不同上下文可能正确也可能需要纠错
# 格式: wrong_word → possible_right_word
_AMBIGUOUS_WORDS = {
    "筛选": "session",
    "绘画": "会话",
    "鸿蒙": "Hermes",
    "荷马": "Hermes",
}

# 纠错prompt模板
_CORRECTION_PROMPT = """你是一个语音输入纠错助手。用户使用语音输入法打字，可能产生同音/近音错误。

已知的错误模式：
{known_patterns}

用户输入："{input}"
当前上下文：{context}

请判断这句话中是否有语音输入导致的错误。如果有，输出纠正后的文本。如果没有错误，输出原文。
只输出纠正后的文本，不要解释。"""


class LLMJudge:
    """使用LLM进行语义纠错判断。"""

    def __init__(self, api_url: str = _API_URL, api_key: str = _API_KEY, model: str = _MODEL):
        self.api_url = api_url
        self.api_key = api_key
        self.model = model
        self._available = True  # 标记API是否可用

    def judge(self, text: str, context: str = "", known_patterns: str = "") -> Optional[str]:
        """判断文本是否需要语义纠错。

        Args:
            text: 待判断文本
            context: 当前对话上下文
            known_patterns: 已知错误模式描述

        Returns:
            纠错后的文本，如果不需要纠错返回None
        """
        if not self._available:
            return None

        try:
            import requests

            # 构建prompt
            prompt = _CORRECTION_PROMPT.format(
                known_patterns=known_patterns or "无",
                input=text,
                context=context or "无",
            )

            # 调用Anthropic Messages API
            response = requests.post(
                self.api_url,
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 200,
                    "temperature": 0,
                },
                timeout=3,  # 3秒超时，不影响对话流畅度
            )

            if response.status_code != 200:
                logger.warning("[voice-correction] LLM API返回错误: %d", response.status_code)
                return None

            result = response.json()
            corrected = result.get("content", [{}])[0].get("text", "").strip()

            # 如果LLM返回了不同的文本，说明有纠错
            if corrected and corrected != text:
                logger.info(
                    "[voice-correction] LLM语义纠错: '%s' → '%s'",
                    text, corrected,
                )
                return corrected

            return None

        except requests.Timeout:
            logger.warning("[voice-correction] LLM API超时")
            return None
        except Exception as exc:
            logger.warning("[voice-correction] LLM调用异常: %s", exc)
            return None

    def has_ambiguous_word(self, text: str) -> bool:
        """检查文本中是否包含歧义词。"""
        for word in _AMBIGUOUS_WORDS:
            if word in text:
                return True
        return False

    def get_ambiguous_info(self, text: str) -> list:
        """获取文本中的歧义词信息。"""
        result = []
        for wrong, right in _AMBIGUOUS_WORDS.items():
            if wrong in text:
                result.append({"wrong": wrong, "right": right})
        return result
