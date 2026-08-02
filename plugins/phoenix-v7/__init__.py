"""Phoenix V7 精简版 — 三模块：抗体库自愈 / 长任务守护 / 幻觉核验

移植自 github.com/xyaz1313/phoenix，只保留三个超出主人现有系统的能力：
1. selfheal.antibody — 错误模式→处理建议查表，3次失败自动升级求助
2. guardrails.loop_signal + tool_guard — /goal 清单强制 + 高危操作换模型复核
3. verify.hallucination — 免费规则预检 + 付费交叉核验

不包含：路由分档(主人有手动五档)、熔断器(主人有anti-loop+dispatch-guard)、
         三层记忆(主人有L0-L3四重记忆+MemOS)、成本记账(无意义)。

钩子接入方式：全走 Hermes 官方 plugin API，不改核心代码。
"""
from __future__ import annotations

import logging
import json
import re
from pathlib import Path
from dataclasses import dataclass

logger = logging.getLogger("phoenix_v7")

_PLUGIN_DIR = Path(__file__).resolve().parent
_STATE_DIR = _PLUGIN_DIR / "state"
_STATE_DIR.mkdir(parents=True, exist_ok=True)

# ═══ 1. 抗体库（自愈） ═════════════════════════════════
_DISABLE_AFTER_FAILURES = 3
_ESCALATE_AFTER_ATTEMPTS = 3


class AntibodyLibrary:
    """错误模式→处理建议查表，含成功率统计+连续失败自动停用。"""

    def __init__(self, storage_path: Path) -> None:
        self._path = storage_path
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._data = self._load()

    def _load(self) -> dict:
        if self._path.exists():
            try:
                return json.loads(self._path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {"entries": {}}

    def _save(self) -> None:
        self._path.write_text(
            json.dumps(self._data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def record(self, error_pattern: str, fix_action: str) -> None:
        self._data["entries"][error_pattern] = {
            "fix": fix_action,
            "consecutive_failures": 0,
            "disabled": False,
        }
        self._save()

    def record_outcome(self, error_pattern: str, success: bool) -> None:
        entry = self._data["entries"].get(error_pattern)
        if entry is None:
            return
        if success:
            entry["consecutive_failures"] = 0
            entry["disabled"] = False
        else:
            entry["consecutive_failures"] += 1
            if entry["consecutive_failures"] >= _DISABLE_AFTER_FAILURES:
                entry["disabled"] = True
        self._save()

    def lookup(self, error_message: str) -> str | None:
        for pattern, entry in self._data["entries"].items():
            if entry.get("disabled"):
                continue
            if pattern in error_message:
                return entry["fix"]
        return None

    def match_pattern(self, error_message: str) -> str | None:
        for pattern, entry in self._data["entries"].items():
            if entry.get("disabled"):
                continue
            if pattern in error_message:
                return pattern
        return None

    def stats(self) -> dict:
        entries = self._data["entries"]
        return {
            "total_patterns": len(entries),
            "disabled_patterns": sum(1 for e in entries.values() if e.get("disabled")),
        }


@dataclass
class HealOutcome:
    escalate: bool
    fix_hint: str | None


class ErrorProcessor:
    def __init__(self, antibody: AntibodyLibrary) -> None:
        self._antibody = antibody
        self._attempt_counts: dict[str, int] = {}
        self._pending_fix: dict[str, str] = {}

    def handle(self, tool_name: str, error_message: str) -> HealOutcome:
        fix = self._antibody.lookup(error_message)
        if fix is not None:
            return HealOutcome(escalate=False, fix_hint=fix)
        key = f"{tool_name}:{error_message}"
        self._attempt_counts[key] = self._attempt_counts.get(key, 0) + 1
        if self._attempt_counts[key] >= _ESCALATE_AFTER_ATTEMPTS:
            return HealOutcome(escalate=True, fix_hint=None)
        return HealOutcome(escalate=False, fix_hint=None)

    def record_pending_fix(self, session_id: str, tool_name: str, pattern: str) -> None:
        self._pending_fix[f"{session_id}:{tool_name}"] = pattern

    def pop_pending_fix(self, session_id: str, tool_name: str) -> str | None:
        return self._pending_fix.pop(f"{session_id}:{tool_name}", None)


_antibody = AntibodyLibrary(storage_path=_STATE_DIR / "antibody.json")
_error_processor = ErrorProcessor(antibody=_antibody)


# ═══ 2. 长任务守护（Loop） ═════════════════════════════
_checklist_seeded: dict[str, tuple[float, bool]] = {}
_pending_loop_approvals: dict[str, bool] = {}
_HIGH_TIERS = ("l2_deep", "l3_critical")
_SAFE_TOOLS = frozenset({"todo", "memory", "session_search"})
_DELEGATE_TOOL = "delegate_task"


def _get_goal_manager(session_id: str):
    from hermes_cli.goals import GoalManager
    return GoalManager(session_id)


def _is_goal_active(session_id: str) -> bool:
    if not session_id:
        return False
    try:
        return bool(_get_goal_manager(session_id).is_active())
    except Exception:
        return False


def _goal_created_at(session_id: str) -> float | None:
    if not session_id:
        return None
    try:
        manager = _get_goal_manager(session_id)
        if not manager.is_active():
            return None
        return manager.state.created_at
    except Exception:
        return None


def _is_checklist_seeded(session_id: str, goal_created_at: float) -> bool:
    entry = _checklist_seeded.get(session_id)
    if entry is None or entry[0] != goal_created_at:
        return False
    return entry[1]


def _mark_checklist_seeded(session_id: str, goal_created_at: float) -> None:
    _checklist_seeded[session_id] = (goal_created_at, True)


def _evaluate_loop_checklist_gate(
    tool_name: str | None, loop_active: bool, checklist_seeded: bool
) -> dict | None:
    if not loop_active or checklist_seeded:
        return None
    if tool_name in _SAFE_TOOLS or tool_name == _DELEGATE_TOOL:
        return None
    return {
        "action": "block",
        "message": (
            "phoenix_v7: Loop模式已激活，请先用 todo 工具列出具体步骤清单，"
            "再继续执行其他操作。"
        ),
        "rule_key": "phoenix_v7_loop_checklist_required",
    }


def _evaluate_tool_guard(
    tier: str | None,
    tool_name: str | None,
    is_scheduled: bool = False,
    is_loop_active: bool = False,
) -> dict | None:
    if tier in _HIGH_TIERS:
        if is_scheduled:
            return {
                "action": "block",
                "message": (
                    f"phoenix_v7: 当前任务判定为 {tier} 档位，但由调度/Loop自动触发，"
                    "没有人能实时批准，本次工具调用已跳过。"
                ),
                "rule_key": "phoenix_v7_scheduled_high_tier_skip",
            }
        if is_loop_active:
            if tool_name == _DELEGATE_TOOL:
                return None
            return {
                "action": "block",
                "message": (
                    f"phoenix_v7: 当前操作判定为 {tier} 档位，Loop模式下没有人工实时"
                    "批准。请先委派一个使用不同模型的评判子Agent复核。"
                ),
                "rule_key": "phoenix_v7_loop_high_tier_needs_evaluator",
            }
        return {
            "action": "approve",
            "message": f"phoenix_v7: 当前任务判定为 {tier} 档位，需要确认后才能执行",
            "rule_key": "phoenix_v7_high_tier",
        }
    return None


# ═══ 3. 幻觉核验 ═══════════════════════════════════════
_VERIFY_SYSTEM_PROMPT = (
    "你是一个严格的事实核验员。下面是另一个AI助手刚生成的回复。"
    "判断这段回复里的关键结论/事实性陈述是否有明显编造、缺乏依据、"
    "或者过度确定的地方。如果发现问题，用一行文字说明具体是哪里、"
    "为什么可疑，开头写\"ISSUE:\"。如果没有发现明显问题，只回复"
    "\"OK\"这一个词，不要写别的。"
)
_REFUSAL_PATTERNS = ("我不能", "无法帮助", "无法提供", "i cannot", "i'm unable to")
_UNCERTAINTY_PATTERNS = (
    "不确定", "不知道", "无法判断", "i don't know", "i'm not sure",
)


def _cheap_pre_check(response_text: str) -> str | None:
    text = (response_text or "").strip()
    if not text:
        return "回复为空"
    if len(text) < 200 and any(p in text for p in _REFUSAL_PATTERNS):
        return "回复疑似拒答"
    if len(text) < 200 and any(p in text for p in _UNCERTAINTY_PATTERNS):
        return "回复疑似不确定/答非所问"
    return None


def _evaluate_hallucination(
    response_text: str, tier: str | None, get_client: callable
) -> str | None:
    if tier not in _HIGH_TIERS:
        return None
    pre_check_issue = _cheap_pre_check(response_text)
    if pre_check_issue is not None:
        return f"⚠️ [phoenix_v7 幻觉核验] {pre_check_issue}\n\n---\n\n{response_text}"
    try:
        client, model = get_client()
    except Exception as exc:
        logger.warning("phoenix_v7 hallucination get_client() failed: %s", exc)
        return None
    if client is None or model is None:
        return None
    try:
        completion = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": _VERIFY_SYSTEM_PROMPT},
                {"role": "user", "content": response_text},
            ],
            max_tokens=200,
            timeout=20,
        )
        verdict = (completion.choices[0].message.content or "").strip()
    except Exception as exc:
        logger.warning("phoenix_v7 hallucination check call failed: %s", exc)
        return None
    if verdict.upper().startswith("ISSUE"):
        parts = re.split(r"[:：]", verdict, maxsplit=1)
        reason = parts[1].strip() if len(parts) == 2 else verdict
        return f"⚠️ [phoenix_v7 幻觉核验] {reason}\n\n---\n\n{response_text}"
    return None


# ═══ session 内状态 ════════════════════════════════════
_last_tier_by_session: dict[str, str] = {}


def _classify_tier(messages: list) -> str:
    """轻量档位判定：只判断是否高危（l2_deep/l3_critical）触发幻觉核验。"""
    if not messages:
        return "l0_trivial"
    last_user_msg = ""
    for msg in reversed(messages):
        if msg.get("role") == "user":
            content = msg.get("content", "")
            if isinstance(content, list):
                content = " ".join(
                    part.get("text", "") for part in content if isinstance(part, dict)
                )
            last_user_msg = str(content)
            break
    if not last_user_msg:
        return "l0_trivial"
    text_len = len(last_user_msg)
    high_risk_keywords = (
        "删除", "格式化", "重装", "部署", "上线", "生产环境",
        "drop", "delete", "rm -rf", "format", "deploy", "production",
        "迁移", "migration", "权限", "permission", "密码", "password",
    )
    if text_len > 500 or any(kw in last_user_msg.lower() for kw in high_risk_keywords):
        return "l2_deep"
    if text_len > 100:
        return "l1_quick"
    return "l0_trivial"


# ═══ 钩子回调 ═══════════════════════════════════════════

def _on_pre_tool_call(**context) -> dict | None:
    tool_name = context.get("tool_name", "")
    session_id = context.get("session_id", "")
    is_scheduled = session_id.startswith("cron_")
    is_loop_active = _is_goal_active(session_id)
    goal_created_at = _goal_created_at(session_id) if is_loop_active else None
    checklist_seeded = (
        _is_checklist_seeded(session_id, goal_created_at)
        if is_loop_active and goal_created_at is not None
        else False
    )
    if is_loop_active:
        directive = _evaluate_loop_checklist_gate(tool_name, is_loop_active, checklist_seeded)
        if directive is not None:
            logger.info("phoenix_v7 loop: tool=%s directive=%s", tool_name, directive["action"])
            return directive
    tier = _last_tier_by_session.get(session_id)
    directive = _evaluate_tool_guard(
        tier, tool_name=tool_name, is_scheduled=is_scheduled, is_loop_active=is_loop_active,
    )
    if (
        directive is not None
        and directive.get("rule_key") == "phoenix_v7_loop_high_tier_needs_evaluator"
        and _pending_loop_approvals.pop(session_id, False)
    ):
        logger.info("phoenix_v7 loop: evaluator approval consumed, allowing tool=%s", tool_name)
        directive = None
    if (
        directive is None
        and is_loop_active
        and tool_name == "todo"
        and not checklist_seeded
        and goal_created_at is not None
    ):
        _mark_checklist_seeded(session_id, goal_created_at)
    if directive is not None:
        logger.info("phoenix_v7 guardrails: tool=%s directive=%s", tool_name, directive["action"])
    return directive


def _on_subagent_stop(**context) -> None:
    parent_session_id = context.get("parent_session_id") or ""
    child_summary = (context.get("child_summary") or "").strip()
    if not parent_session_id or not child_summary:
        return
    if child_summary.upper().startswith("APPROVED"):
        _pending_loop_approvals[parent_session_id] = True
        logger.info("phoenix_v7 loop: evaluator approved for session=%s", parent_session_id)


def _on_llm_request(request: dict, **context) -> dict | None:
    messages = request.get("messages") or context.get("conversation_history") or []
    tier = _classify_tier(messages)
    session_id = context.get("session_id", "")
    if session_id:
        _last_tier_by_session[session_id] = tier
    return None  # 不改模型——主人有手动五档


def _on_transform_llm_output(**context) -> str | None:
    response_text = context.get("response_text") or ""
    if not response_text:
        return None
    session_id = context.get("session_id", "")
    tier = _last_tier_by_session.get(session_id)
    try:
        from agent.auxiliary_client import get_text_auxiliary_client
        result = _evaluate_hallucination(
            response_text, tier, lambda: get_text_auxiliary_client(task="hallucination_check")
        )
    except ImportError:
        return None
    except Exception as exc:
        logger.warning("phoenix_v7 hallucination check error: %s", exc)
        return None
    if result is not None:
        logger.info("phoenix_v7 verify: hallucination flagged, tier=%s", tier)
    return result


def _on_tool_execution(tool_name: str, args: dict, next_call, **context):
    session_id = context.get("session_id", "")
    try:
        result = next_call(args)
    except Exception as exc:
        error_message = str(exc)
        outcome = _error_processor.handle(tool_name=tool_name, error_message=error_message)
        if outcome.fix_hint:
            logger.info("phoenix_v7 selfheal: %s -> hint: %s", tool_name, outcome.fix_hint)
            matched_pattern = _antibody.match_pattern(error_message)
            if matched_pattern is not None:
                _antibody.record_outcome(matched_pattern, success=False)
                _error_processor.record_pending_fix(session_id, tool_name, matched_pattern)
            raise RuntimeError(
                f"{exc}\n[phoenix_v7 selfheal 建议] {outcome.fix_hint}"
            ) from exc
        if outcome.escalate:
            _antibody.record(error_message[:200], "未知错误，人工介入后请补充处理方式")
            logger.warning("phoenix_v7 selfheal: %s failed 3x, escalating", tool_name)
        raise
    else:
        pattern = _error_processor.pop_pending_fix(session_id, tool_name)
        if pattern is not None:
            _antibody.record_outcome(pattern, success=True)
            logger.info("phoenix_v7 selfheal: %s succeeded after hint", tool_name)
        return result


# ═══ CLI ═══════════════════════════════════════════════

def _handle_status_cli(args) -> None:
    antibody_stats = _antibody.stats()
    print(
        "phoenix_v7 精简版状态\n"
        f"  模块: 自愈抗体库 / 长任务守护 / 幻觉核验\n"
        f"  抗体库: {antibody_stats['total_patterns']} 个已知模式"
        f"（{antibody_stats['disabled_patterns']} 个已停用）\n"
        f"  幻觉核验: 免费预检(规则) + 付费交叉核验(auxiliary_client)\n"
        f"  长任务守护: 读取 Hermes 原生 /goal 状态"
    )


def _setup_status_cli(subparser) -> None:
    pass


# ═══ 插件注册 ═══════════════════════════════════════════

def register(ctx) -> None:
    logger.info("phoenix_v7: 精简版插件注册（自愈+长任务守护+幻觉核验）")
    ctx.register_middleware("llm_request", _on_llm_request)
    ctx.register_middleware("tool_execution", _on_tool_execution)
    ctx.register_hook("pre_tool_call", _on_pre_tool_call)
    ctx.register_hook("subagent_stop", _on_subagent_stop)
    ctx.register_hook("transform_llm_output", _on_transform_llm_output)
    ctx.register_cli_command(
        "phoenix-status",
        help="查看不死鸟精简版状态",
        setup_fn=_setup_status_cli,
        handler_fn=_handle_status_cli,
        description="hermes phoenix-status",
    )
