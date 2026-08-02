"""
反循环熔断器 (Anti-Loop Breaker)

功能:
    检测单 session 内连续 API 调用是否"无新进展"。
    连续 15 次无新进展 (指纹重复率高), 触发熔断:
      1. 注入强提醒让 AI 停下转人工
      2. 通过 Telegram 通知主人

指纹算法:
    提取本轮回复的特征: 工具调用名 + 参数 hash + 错误关键词 + 回复内容 hash
    如果最近 15 次调用只有 <=2 种指纹, 判定为"无新进展"

状态持久化:
    每个 session 一个 JSON 状态文件, 记录调用历史和熔断状态
    状态文件损坏时自动重置, 永不影响 gateway 运行

作者: Simon
创建: 2026-06-29
"""

import json
import hashlib
import os
import time
import re
import subprocess
from pathlib import Path

# ===== 配置 (从 .env 读取, 有默认值) =====
THRESHOLD = int(os.environ.get("ANTI_LOOP_THRESHOLD", "15"))
WINDOW = int(os.environ.get("ANTI_LOOP_WINDOW", "30"))
TRIP_FINGERPRINT_TYPES = 2  # 最近 THRESHOLD 次只有 <=2 种指纹 -> 熔断

# v1.1 白名单：这些工具序列是正常的编码迭代，不算循环
# 格式：工具名集合，如果本轮调用的工具名是白名单中任一，跳过循环检测
WHITELIST_TOOLS = {
    "write_file", "patch", "execute_code", "read_file", "search_files",
    "terminal",  # terminal 调用可能是测试/运行
}

# 白名单序列模式：连续调用这些工具不算循环
# 如果最近N轮的工具都在白名单里，且指纹不完全相同（有进展），则豁免
WHITELIST_MAX_CONSECUTIVE = 8  # 连续8轮白名单工具调用内不熔断

# 状态目录
_hermes_home = os.environ.get("HERMES_HOME", os.path.expanduser("~/.hermes"))
STATE_DIR = Path(_hermes_home) / os.environ.get("ANTI_LOOP_STATE_DIR", ".loop_state")

# Telegram 通知 (可选)
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_ALLOWED_USERS", "")
TELEGRAM_PROXY = os.environ.get("TELEGRAM_PROXY", "")


def register(ctx):
    """注册 hooks"""
    ctx.register_hook("post_llm_call", _on_post_llm_call)
    ctx.register_hook("pre_llm_call", _on_pre_llm_call)


def _extract_fingerprint(assistant_response, conversation_history):
    """
    生成本轮回复的指纹。

    提取特征:
      1. 工具调用名 (tool_call name)
      2. 工具调用参数 hash (前 200 字符)
      3. 错误关键词
      4. 回复内容 hash (前 500 字符)

    返回: 指纹字符串
    """
    try:
        resp_str = str(assistant_response) if assistant_response else ""
        history_str = str(conversation_history) if conversation_history else ""

        # 1. 提取工具调用名
        tool_calls = []
        # 匹配常见工具调用模式
        tool_patterns = [
            r'"name"\s*:\s*"([^"]+)"',           # JSON 格式
            r"<tool_call[^>]*name=[\"']([^\"']+)",  # XML 格式
            r"function[\"']?\s*:\s*[\"']([^\"']+)",  # function call
            r"(?:Run|Use|Call)\s+(?:the\s+)?(\w+)\s+tool",  # 自然语言
        ]
        for pattern in tool_patterns:
            matches = re.findall(pattern, resp_str, re.IGNORECASE)
            tool_calls.extend(matches[:3])  # 最多取 3 个

        # 2. 工具参数 hash (从历史里提取最近的工具调用参数)
        args_hash = ""
        args_match = re.search(r'"arguments"\s*:\s*(\{[^}]{0,200})', resp_str)
        if args_match:
            args_hash = hashlib.md5(args_match.group(1).encode()).hexdigest()[:6]

        # 3. 错误关键词
        error_keywords = []
        error_patterns = [
            r"(error|failed|failure|exception|traceback|报错|失败|错误|异常)",
            r"(\b\d{3}\b\s*(?:Error|Exception))",  # HTTP 错误码
            r"(FileNotFoundError|PermissionError|KeyError|ValueError|TypeError)",
        ]
        for pattern in error_patterns:
            matches = re.findall(pattern, resp_str, re.IGNORECASE)
            if matches:
                error_keywords.extend(matches[:2])

        # 4. 回复内容 hash (前 500 字符, 去除动态部分)
        resp_clean = re.sub(r"\d{10,}", "", resp_str[:500])  # 去时间戳
        resp_clean = re.sub(r"0x[0-9a-f]+", "", resp_clean)  # 去内存地址
        resp_hash = hashlib.md5(resp_clean.encode()).hexdigest()[:8]

        # 组合指纹
        tool_part = ",".join(sorted(set(tool_calls[:3])))
        error_part = ",".join(sorted(set(error_keywords[:2])))
        fingerprint = f"{tool_part}|{args_hash}|{error_part}|{resp_hash}"

        return fingerprint
    except Exception:
        # 任何异常返回随机值, 避免误判
        return f"err_{int(time.time()) % 1000}"


def _load_state(session_id):
    """加载 session 状态"""
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        state_file = STATE_DIR / f"{session_id}.json"
        if state_file.exists():
            state = json.loads(state_file.read_text(encoding="utf-8"))
            # 校验结构
            if "calls" not in state:
                state = {"calls": [], "tripped": False}
            return state
    except Exception:
        pass
    return {"calls": [], "tripped": False}


def _save_state(session_id, state):
    """保存 session 状态"""
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        state_file = STATE_DIR / f"{session_id}.json"
        state_file.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def _notify_human(session_id, trip_count, recent_fps):
    """通过 Telegram 通知主人"""
    try:
        if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
            return

        msg = (
            f"🚨 反循环熔断器触发\n"
            f"Session: {session_id[:16]}...\n"
            f"连续 {trip_count} 次无新进展\n"
            f"指纹: {recent_fps[:3]}...\n"
            f"请主人介入处理"
        )

        # 用 curl 发送 (跨平台)
        cmd = [
            "curl", "-s", "-X", "POST",
            f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
            "-d", f"chat_id={TELEGRAM_CHAT_ID}",
            "-d", f"text={msg}",
        ]
        if TELEGRAM_PROXY:
            cmd.extend(["--proxy", TELEGRAM_PROXY])

        subprocess.run(cmd, capture_output=True, timeout=10)
    except Exception:
        pass


def _on_post_llm_call(session_id, user_message, assistant_response,
                      conversation_history, model, platform, **_):
    """
    post_llm_call hook: 记录每次调用, 检测无新进展

    参数:
        session_id: 会话 ID
        user_message: 用户本轮输入
        assistant_response: 模型本轮回复
        conversation_history: 完整对话历史
        model: 当前模型名
        platform: 平台 (cli/telegram/discord 等)
    """
    try:
        state = _load_state(session_id)

        # 计算本轮指纹
        fp = _extract_fingerprint(assistant_response, conversation_history)

        # 提取本轮使用的工具名（用于白名单判断）
        tool_name = ""
        resp_str = str(assistant_response) if assistant_response else ""
        for tp in [
            r'"name"\s*:\s*"([^"]+)"',
            r"<tool_call[^>]*name=[\"']([^\"']+)",
        ]:
            m = re.search(tp, resp_str, re.IGNORECASE)
            if m:
                tool_name = m.group(1)
                break

        is_whitelisted = tool_name in WHITELIST_TOOLS

        state["calls"].append({
            "fp": fp,
            "ts": time.time(),
            "model": str(model)[:30] if model else "",
            "tool": tool_name,
            "whitelisted": is_whitelisted,
        })

        # 只保留最近 WINDOW 次
        state["calls"] = state["calls"][-WINDOW:]

        # 检测连续无新进展
        recent = state["calls"][-THRESHOLD:]
        if len(recent) >= THRESHOLD:
            unique_fps = set(c["fp"] for c in recent)
            if len(unique_fps) <= TRIP_FINGERPRINT_TYPES:
                # v1.1 白名单豁免：如果最近N轮都是白名单工具且有不同指纹，豁免
                whitelisted_count = sum(1 for c in recent if c.get("whitelisted"))
                has_progress = len(unique_fps) > 1  # 指纹不完全相同=有进展
                if whitelisted_count >= len(recent) * 0.7 and has_progress and len(recent) <= WHITELIST_MAX_CONSECUTIVE:
                    # 70%以上是白名单工具 + 有进展 + 不超过8轮 → 豁免
                    pass
                else:
                    # 触发熔断!
                    if not state.get("tripped"):
                        state["tripped"] = True
                        state["tripped_at"] = time.time()
                        state["trip_count"] = len(recent)
                        state["trip_fingerprints"] = list(unique_fps)
                        _notify_human(session_id, len(recent), list(unique_fps))

        _save_state(session_id, state)
    except Exception:
        pass


def _on_pre_llm_call(session_id, user_message, conversation_history, model, platform, **_):
    """
    pre_llm_call hook: 如果已熔断, 注入强提醒

    返回:
        None: 无操作
        {"context": "..."}: 注入上下文提醒
    """
    try:
        state = _load_state(session_id)

        if state.get("tripped"):
            trip_count = state.get("trip_count", THRESHOLD)
            return {
                "context": (
                    f"\n\n🚨🚨🚨 反循环熔断器已触发 🚨🚨🚨\n"
                    f"检测到连续 {trip_count} 次无新进展, 当前任务已陷入死循环。\n"
                    f"【强制要求】\n"
                    f"1. 立即停止当前操作, 不要重试相同工具\n"
                    f"2. 报告主人当前卡点 (卡在哪一步、试过什么)\n"
                    f"3. 等待主人指令, 不得继续自动重试\n"
                    f"重复: 不得继续自动重试, 必须转人工!\n"
                    f"(如已解决, 主人会通过 /reset_loop 清除熔断状态)"
                )
            }
    except Exception:
        pass
    return None


def reset_session(session_id):
    """重置 session 的熔断状态 (主人确认问题解决后调用)"""
    try:
        state = _load_state(session_id)
        state["tripped"] = False
        state["tripped_at"] = None
        state["calls"] = []
        _save_state(session_id, state)
        return True
    except Exception:
        return False


def reset_all():
    """重置所有 session 的熔断状态"""
    try:
        if STATE_DIR.exists():
            for f in STATE_DIR.glob("*.json"):
                f.unlink()
        return True
    except Exception:
        return False
