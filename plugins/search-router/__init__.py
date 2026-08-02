"""search-router plugin — 智能搜索路由注入器。

pre_llm_call 钩子：分析用户消息中的任务关键词，匹配任务类型，
注入对应的搜索渠道建议块。让 AI 知道"这个任务该搜哪些渠道"。

匹配基于 search-sources-handbook.md 的 11 渠道分类体系。
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# ── 任务类型 → 搜索渠道映射 ──────────────────────────────────────────────

# 每个任务类型对应一组关键词，匹配到就注入对应渠道建议
# 格式: (任务类型名, 匹配关键词列表, 主渠道, 次渠道, MCP工具名)
TASK_PATTERNS: List[Tuple[str, List[str], List[str], List[str], List[str]]] = [
    (
        "AI模型/数据集",
        ["模型", "model", "llm", "大语言", "embedding", "transformer", "stable diffusion",
         "数据集", "dataset", "微调", "fine-tune", "lora", "gguf", "量化", "quantiz",
         "huggingface", "hugging face", "hf", "onnx", "reranker"],
        ["⑧Hugging Face", "⑨ModelScope"],
        ["②GitHub", "⑨AI Studio(百度)"],
        ["mcp__wigolo__search", "mcp__tavily__tavily_search"],
    ),
    (
        "找库/代码/开源项目",
        ["库", "library", "sdk", "包", "package", "框架", "framework",
         "开源", "open source", "repo", "仓库", "项目", "project",
         "npm", "pypi", "pip", "cargo", "nuget"],
        ["②GitHub", "③npm/pypi"],
        ["⑩Gitee", "⑪对应语言包管理器"],
        ["mcp__github__search_repositories", "mcp__wigolo__search"],
    ),
    (
        "找插件/IDE扩展",
        ["插件", "plugin", "extension", "扩展", "vscode", "vs code",
         "marketplace", "cursor", "trae", "windsurf", "jetbrains",
         "ide", "编辑器"],
        ["①VS Code Marketplace"],
        ["④掘金/CSDN", "②GitHub"],
        ["mcp__wigolo__search", "mcp__tavily__tavily_search"],
    ),
    (
        "国内开源项目",
        ["国内", "中文", "gitee", "码云", "gitcode", "极狐", "jihulab",
         "atomgit", "gitlink", "coding", "腾讯开源", "阿里开源"],
        ["⑩Gitee", "⑩GitCode"],
        ["②GitHub", "④掘金/CSDN"],
        ["mcp__wigolo__search"],
    ),
    (
        "Rust生态",
        ["rust", "cargo", "crate", "crates.io"],
        ["⑪crates.io", "②GitHub"],
        ["③npm(如有js绑定)"],
        ["mcp__wigolo__search", "mcp__tavily__tavily_search"],
    ),
    (
        "Go生态",
        ["golang", "go ", "go语言", "pkg.go.dev"],
        ["⑪pkg.go.dev", "②GitHub"],
        [],
        ["mcp__wigolo__search"],
    ),
    (
        "Java生态",
        ["java", "maven", "gradle", "jvm", "spring", "kotlin"],
        ["⑪MVN Repository", "②GitHub"],
        [],
        ["mcp__wigolo__search"],
    ),
    (
        "容器/部署",
        ["docker", "容器", "container", "镜像", "image", "k8s", "kubernetes",
         "deploy", "部署", "compose"],
        ["⑪Docker Hub", "②GitHub"],
        ["③npm(如有前端)"],
        ["mcp__wigolo__search", "mcp__tavily__tavily_search"],
    ),
    (
        "中文教程/踩坑",
        ["教程", "tutorial", "踩坑", "避坑", "怎么", "如何",
         "掘金", "csdn", "知乎", "segmentfault", "思否"],
        ["④掘金/CSDN"],
        ["②GitHub", "⑩Gitee"],
        ["mcp__wigolo__search", "mcp__duckduckgo__search"],
    ),
    (
        "网页抓取/内容提取",
        ["抓取", "scrape", "crawl", "爬虫", "提取", "extract",
         "网页内容", "网页正文", "html", "markdown"],
        ["Firecrawl(scrape/extract)", "wigolo(fetch/crawl)"],
        ["Jina Reader"],
        ["mcp__firecrawl__firecrawl_scrape", "mcp__wigolo__fetch", "mcp__wigolo__crawl"],
    ),
    (
        "深度研究/多步调研",
        ["调研", "research", "深入分析", "对比", "综述", "survey",
         "多步", "综合分析", "全方位"],
        ["wigolo(research)", "Tavily(research)"],
        ["②GitHub + ④中文"],
        ["mcp__wigolo__research", "mcp__tavily__tavily_research", "mcp__wigolo__agent"],
    ),
]

# ── 关键词匹配 ────────────────────────────────────────────────────────────

def _match_task_types(user_message: str) -> List[Tuple[str, List[str], List[str], List[str]]]:
    """分析用户消息，返回匹配到的任务类型列表。"""
    msg_lower = user_message.lower()
    matches = []
    seen_types = set()

    for task_type, keywords, primary, secondary, mcp_tools in TASK_PATTERNS:
        if task_type in seen_types:
            continue
        for kw in keywords:
            if kw.lower() in msg_lower:
                matches.append((task_type, primary, secondary, mcp_tools))
                seen_types.add(task_type)
                break

    return matches


def _build_injection_block(matches: List[Tuple[str, List[str], List[str], List[str]]]) -> str:
    """构建注入到 LLM context 的搜索渠道建议块。"""
    if not matches:
        return ""

    lines = [
        "<search-routing>",
        "  ## 本次任务建议搜索渠道（先搜再做铁律）",
        "  根据用户消息识别到以下任务类型，请按建议渠道搜索，至少2渠道交叉：",
        "",
    ]

    for task_type, primary, secondary, mcp_tools in matches:
        lines.append(f"  ### {task_type}")
        lines.append(f"  - 主渠道: {', '.join(primary)}")
        if secondary:
            lines.append(f"  - 次选: {', '.join(secondary)}")
        if mcp_tools:
            lines.append(f"  - MCP工具: {', '.join(mcp_tools)}")
        lines.append("")

    lines.extend([
        "  ### 搜索规则",
        "  1. 至少搜2个渠道交叉验证",
        "  2. 优先用 MCP 工具（已对接5套搜索引擎）",
        "  3. 找到方案先汇报，不直接动手写代码",
        "  4. star>100 的项目可直接用/封装",
        "</search-routing>",
    ])

    return "\n".join(lines)


# ── pre_llm_call 钩子 ─────────────────────────────────────────────────────

# 节流：同一 session 的相同注入不重复
_last_injection: Dict[str, str] = {}
_last_message_hash: Dict[str, str] = {}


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
    """LLM 调用前注入搜索渠道建议。"""
    try:
        # user_message may be a list (multimodal content blocks) or a string
        if isinstance(user_message, list):
            # Extract text from content blocks
            text_parts = []
            for block in user_message:
                if isinstance(block, dict) and block.get("type") == "text":
                    text_parts.append(str(block.get("text", "")))
                elif isinstance(block, str):
                    text_parts.append(block)
            user_message = " ".join(text_parts)
        if not isinstance(user_message, str) or not user_message.strip():
            return None

        sid = session_id or "default"

        # 节流：如果上次注入的内容和这次一样，不重复注入
        msg_hash = str(hash(user_message[:200]))
        if _last_message_hash.get(sid) == msg_hash:
            return None
        _last_message_hash[sid] = msg_hash

        # 匹配任务类型
        matches = _match_task_types(user_message)
        if not matches:
            return None

        # 构建注入块
        block = _build_injection_block(matches)
        if not block:
            return None

        _last_injection[sid] = block
        return {"context": block}

    except Exception as exc:
        logger.error("[search-router] pre_llm_call 异常: %s", exc)
        return None


# ── 插件注册 ──────────────────────────────────────────────────────────────

def register(ctx):
    """注册插件钩子。"""
    ctx.register_hook("pre_llm_call", _on_pre_llm_call)
    logger.info("[search-router] 已注册 pre_llm_call 钩子")
