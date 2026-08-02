"""词典管理模块 — 加载静态纠错词典和学习词典。

静态词典: ~/.hermes/data/voice_corrections.yaml
学习词典: ~/.hermes/data/voice_learning.json
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Dict, List, Optional

import yaml

logger = logging.getLogger(__name__)

_DEFAULT_STATIC_PATH = os.path.join(
    os.path.expanduser("~"), ".hermes", "data", "voice_corrections.yaml"
)
_DEFAULT_LEARNING_PATH = os.path.join(
    os.path.expanduser("~"), ".hermes", "data", "voice_learning.json"
)


def _as_list(value: Any, name: str, source: str) -> List[Dict[str, Any]]:
    """强制把 yaml/json 解析结果规整为 list[dict]。

    并发写入或手改数据文件时，规则字段可能被写成 dict 或裸标量，
    直接 concat 会触发 TypeError。这里统一兜底。
    """
    if isinstance(value, list):
        return value
    logger.warning(
        "[voice-correction] %s 期望 list，实际 %s，置空 (来源: %s)",
        name,
        type(value).__name__,
        source,
    )
    return []


class VoiceDictionary:
    """管理静态纠错规则和学习到的规则。"""

    def __init__(
        self,
        static_path: str = _DEFAULT_STATIC_PATH,
        learning_path: str = _DEFAULT_LEARNING_PATH,
    ):
        self.static_path = static_path
        self.learning_path = learning_path
        self.static_rules: List[Dict[str, Any]] = []
        self.learned_rules: List[Dict[str, Any]] = []
        self.domain_whitelist: List[str] = []
        self.load()

    # ------------------------------------------------------------------
    # 加载
    # ------------------------------------------------------------------

    def load(self) -> None:
        """加载静态词典和学习词典。"""
        self._load_static()
        self._load_learned()

    def _load_static(self) -> None:
        """从 YAML 加载静态纠错规则。"""
        try:
            if not os.path.exists(self.static_path):
                logger.warning("[voice-correction] 静态词典不存在: %s", self.static_path)
                return
            with open(self.static_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
            self.static_rules = _as_list(
                data.get("corrections", []), "corrections", self.static_path
            )
            whitelist = data.get("domain_whitelist", [])
            if not isinstance(whitelist, list):
                logger.warning(
                    "[voice-correction] domain_whitelist 期望 list，实际 %s，置空 (来源: %s)",
                    type(whitelist).__name__,
                    self.static_path,
                )
                whitelist = []
            self.domain_whitelist = whitelist
            logger.info(
                "[voice-correction] 加载静态规则 %d 条, 领域关键词 %d 个",
                len(self.static_rules),
                len(self.domain_whitelist),
            )
        except Exception as exc:
            logger.error("[voice-correction] 加载静态词典失败: %s", exc)
            self.static_rules = []
            self.domain_whitelist = []

    def _load_learned(self) -> None:
        """从 JSON 加载学习词典。"""
        try:
            if not os.path.exists(self.learning_path):
                logger.info("[voice-correction] 学习词典不存在，将在首次写入时创建")
                self.learned_rules = []
                return
            with open(self.learning_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.learned_rules = _as_list(
                data.get("learned_corrections", []),
                "learned_corrections",
                self.learning_path,
            )
            logger.info("[voice-correction] 加载学习规则 %d 条", len(self.learned_rules))
        except Exception as exc:
            logger.error("[voice-correction] 加载学习词典失败: %s", exc)
            self.learned_rules = []

    # ------------------------------------------------------------------
    # 查询
    # ------------------------------------------------------------------

    def get_all_rules(self) -> List[Dict[str, Any]]:
        """返回所有纠错规则（静态 + 学习）。

        loader 已做类型校验，这里再兜底一次，防止并发场景下
        learned_rules 在加载后被改成非 list 触发 TypeError。
        """
        static = self.static_rules if isinstance(self.static_rules, list) else []
        learned = self.learned_rules if isinstance(self.learned_rules, list) else []
        return static + learned

    def get_domain_keywords(self) -> List[str]:
        """返回领域关键词白名单（小写）。"""
        return [kw.lower() for kw in self.domain_whitelist]

    # ------------------------------------------------------------------
    # 写入（学习模块调用）
    # ------------------------------------------------------------------

    def add_learned_rule(
        self,
        wrong: str,
        right: str,
        context: List[str],
        confidence: float = 0.5,
    ) -> None:
        """添加学习到的新规则并持久化。

        Args:
            wrong: 错误词/短语
            right: 正确词/短语
            context: 上下文条件列表（["*"] 表示任何上下文）
            confidence: 初始置信度 0-1
        """
        rule = {
            "wrong": wrong,
            "right": right,
            "context": context,
            "confidence": confidence,
            "learned_count": 1,
        }
        self.learned_rules.append(rule)
        self._save_learned()

    def update_learned_confidence(self, index: int, delta: float) -> None:
        """调整学习规则的置信度。

        Args:
            index: 在 learned_rules 中的索引
            delta: 置信度变化值（正=增强，负=减弱）
        """
        try:
            if 0 <= index < len(self.learned_rules):
                rule = self.learned_rules[index]
                rule["confidence"] = max(
                    0.0, min(1.0, rule.get("confidence", 0.5) + delta)
                )
                rule["learned_count"] = rule.get("learned_count", 1) + 1
                self._save_learned()
        except Exception as exc:
            logger.error("[voice-correction] 更新学习规则失败: %s", exc)

    def _save_learned(self) -> None:
        """持久化学习词典到 JSON 文件。"""
        try:
            os.makedirs(os.path.dirname(self.learning_path), exist_ok=True)
            data = {
                "version": 1,
                "learned_corrections": self.learned_rules,
                "statistics": {
                    "total_learned": len(self.learned_rules),
                    "total_applied": sum(
                        r.get("learned_count", 1) for r in self.learned_rules
                    ),
                    "total_rejected": 0,
                },
            }
            with open(self.learning_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(
                "[voice-correction] 学习词典已保存: %d 条规则", len(self.learned_rules)
            )
        except Exception as exc:
            logger.error("[voice-correction] 保存学习词典失败: %s", exc)
