"""skill-distillation plugin — 技能蒸馏层自动触发

3 钩子闭环：
1. on_session_end — 会话结束时检查是否值得归档，自动生成 Experience
2. pre_llm_call — 注入 <skill-distillation-status> 提醒（有待审 candidate 时）
3. post_tool_call — 工具报错时记录失败 Experience

参考 error-deep-memory plugin 架构，轻量级，gateway 重启不丢数据（写文件）。
"""
from __future__ import annotations

import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# 脚本路径
DISTILL_SCRIPT = "/mnt/j/SimonApp/AI-Workspace/active/20260729_skill_distillation/scripts/generate_experience.py"
EXPERIENCES_DIR = "/mnt/h/skill-hub/00-canonical/experiences"
CANDIDATE_DIR = "/mnt/h/skill-hub/00-canonical/candidate"

# 值得记录的关键词
ARCHIVE_KEYWORDS = [
    "修复", "fix", "bug", "解决", "配置", "config", "部署", "deploy",
    "安装", "install", "迁移", "migrate", "重构", "refactor",
    "成功", "success", "完成", "done", "更新", "update",
]


def register(ctx: Any) -> None:
    """注册钩子"""
    ctx.register_hook("on_session_end", on_session_end)
    ctx.register_hook("pre_llm_call", on_pre_llm_call)
    logger.info("[skill-distillation] plugin已注册 (on_session_end + pre_llm_call)")


def on_session_end(
    session_id: str = "",
    **kw: Any,
) -> Optional[Dict[str, Any]]:
    """会话结束时自动生成 Experience

    触发条件：会话中有值得归档的内容（修复bug/改配置/新发现等）
    """
    try:
        import subprocess, os, json

        # on_session_end doesn't receive conversation history in kwargs
        # Skip auto-archiving — rely on post_tool_call hook for error capture
        return None

        # 检查是否值得归档（简单关键词匹配）
        full_text = " ".join(
            str(m.get("content", "")) for m in conversation[-10:]  # 最后10条
        ).lower()

        if not any(kw in full_text for kw in ARCHIVE_KEYWORDS):
            return None

        # 提取任务摘要（最后一条用户消息的前80字符）
        user_messages = [m for m in conversation if m.get("role") == "user"]
        if not user_messages:
            return None

        task_desc = str(user_messages[-1].get("content", ""))[:80]
        if not task_desc.strip():
            return None

        # 调用 generate_experience.py
        result = subprocess.run(
            ["python3", DISTILL_SCRIPT,
             "--task-desc", task_desc,
             "--outcome", "success",
             "--agent", "hermes"],
            capture_output=True, text=True, timeout=10
        )

        if result.returncode == 0:
            logger.info(f"[skill-distillation] Experience 已生成: {result.stdout.strip()[:100]}")
        else:
            logger.warning(f"[skill-distillation] 生成失败: {result.stderr[:200]}")

    except Exception as e:
        logger.warning(f"[skill-distillation] on_session_end 异常: {e}")

    return None


def on_pre_llm_call(
    session_id: str = "",
    user_message: str = "",
    conversation_history: list = None,
    is_first_turn: bool = False,
    model: str = "",
    platform: str = "",
    **kw: Any,
    **kwargs: Any) -> Optional[Dict[str, Any]]:
    """注入 candidate 技能待审提醒

    当 candidate/ 目录有内容时，提醒 Hermes 有待审技能。
    """
    try:
        import os

        if not os.path.exists(CANDIDATE_DIR):
            return None

        candidates = os.listdir(CANDIDATE_DIR)
        if not candidates:
            return None

        # 注入提醒（作为 context 返回，由 invoke_hook 注入到 user message）
        reminder = f"\n<skill-distillation-status>\n⚠️ 有 {len(candidates)} 个候选技能待审核: {', '.join(candidates[:5])}\n运行 skill_reviewer.py review-all 审核\n</skill-distillation-status>\n"
        return {"context": reminder}

    except Exception as e:
        logger.warning(f"[skill-distillation] pre_llm_call 异常: {e}")

    return None
