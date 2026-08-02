#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pre_exit_archive.py — 结束对话前置归档脚本

被 Stop hook / notify / AI 手动调用，在会话结束前自动归档。
归档完才放行结束流程。全程 try/except，失败不阻断退出。

调用方式:
    # CC Stop hook 调用
    python3 pre_exit_archive.py --agent claude_code --transcript /path/to.jsonl --session-id xxx --cwd /path

    # Codex notify 调用  
    python3 pre_exit_archive.py --agent codex --session-id xxx

    # AI 手动调用（Trae/OpenClaw）
    python3 pre_exit_archive.py --agent trae --topic "修复了XX"

    # 只指定 agent，无 transcript（从环境变量推断）
    python3 pre_exit_archive.py --agent hermes

退出码: 0=归档成功(或无可归档), 1=归档失败(不阻断退出,仅记日志)
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

# 路径自适应
sys.path.insert(0, str(Path(__file__).parent))
try:
    from paths import HERMES_ROOT, MEMORIES_DIR, ARCHIVE_FILE, SCRIPTS_DIR
except ImportError:
    HERMES_ROOT = Path("/home/simon/.hermes") if Path("/home/simon/.hermes").exists() else Path(r"/home/simon/.hermes")
    MEMORIES_DIR = HERMES_ROOT / "memories"
    ARCHIVE_FILE = MEMORIES_DIR / "shared-session-archive.md"
    SCRIPTS_DIR = HERMES_ROOT / "scripts" / "memory"

# agent 标识映射
AGENT_LABELS = {
    "claude_code": "Claude Code",
    "claude_code_wsl": "Claude Code (WSL)",
    "claude_code_win": "Claude Code (Win)",
    "codex": "Codex",
    "codex_desktop": "Codex Desktop",
    "codex_cli": "Codex CLI (WSL)",
    "trae": "TRaE",
    "hermes": "Hermes",
    "openclaw": "OpenClaw",
    "carry": "Carry",
}

# 判断是否值得归档的关键词
WORTHWHILE_PATTERNS = [
    r"\b(Edit|Write|MultiEdit|NotebookEdit|apply_patch)\b",
    r"\b(shell_command|Bash|terminal)\b",
    r"\b(fix|repair|install|deploy|config|setup)\b",
    r"修改|修复|部署|配置|安装|重构|优化",
]


def scan_transcript(transcript_path: str) -> dict:
    """扫描 transcript，提取归档关键信息"""
    info = {
        "tool_calls": 0,
        "files_changed": set(),
        "commands_run": [],
        "last_user_msg": "",
        "last_asst_msg": "",
        "has_real_work": False,
    }
    
    if not transcript_path:
        return info
    
    try:
        p = Path(transcript_path)
        if not p.exists():
            return info
        
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    obj = json.loads(line)
                except (json.JSONDecodeError, ValueError):
                    continue
                
                # 提取用户消息
                msg = obj.get("message") or obj.get("payload") or {}
                role = msg.get("role") or obj.get("role") or obj.get("type", "")
                
                if role in ("user", "human"):
                    content = msg.get("content", "")
                    if isinstance(content, list):
                        content = " ".join(c.get("text", "") for c in content if isinstance(c, dict))
                    if content and len(content) < 500:
                        info["last_user_msg"] = content[:200]
                
                elif role in ("assistant", "agent_message"):
                    content = msg.get("content", "")
                    if isinstance(content, list):
                        content = " ".join(c.get("text", "") for c in content if isinstance(c, dict))
                    if content:
                        info["last_asst_msg"] = content[:300]
                
                # 统计工具调用
                if obj.get("type") == "function_call" or "function_call" in str(obj.get("payload", "")):
                    info["tool_calls"] += 1
                    # 提取文件路径
                    args_str = str(obj.get("arguments", "") or obj.get("payload", {}).get("arguments", ""))
                    file_match = re.findall(r'"(?:file_path|path|notebook_path)"\s*:\s*"([^"]+)"', args_str)
                    info.get("files_changed", []).update(file_match)
                    # 提取命令
                    cmd_match = re.findall(r'"(?:command|cmd)"\s*:\s*"([^"]{5,100})', args_str)
                    info["commands_run"].extend(cmd_match[:3])  # 最多记3条
                
                # Codex rollout 格式
                if obj.get("type") == "response_item":
                    payload = obj.get("payload", {})
                    if payload.get("type") == "function_call":
                        info["tool_calls"] += 1
                        args_str = payload.get("arguments", "")
                        file_match = re.findall(r'"(?:file_path|path)"\s*:\s*"([^"]+)"', args_str)
                        info.get("files_changed", []).update(file_match)
                
                # 检查是否有实质性工作
                line_str = line.lower()
                for pattern in WORTHWHILE_PATTERNS:
                    if re.search(pattern, line, re.IGNORECASE):
                        info["has_real_work"] = True
                        break
                        
    except Exception as e:
        sys.stderr.write(f"[pre_exit_archive] scan_transcript error: {e}\n")
    
    return info


def is_worth_archiving(info: dict, topic: str = "") -> bool:
    """判断本次会话是否值得归档"""
    # 手动指定了 topic → 一定归档
    if topic:
        return True
    # 有工具调用 + 有改文件 → 值得
    if len(info.get("tool_calls", [])) >= 2 and info.get("files_changed", []):
        return True
    # 检测到实质性工作关键词
    if info["has_real_work"]:
        return True
    # 纯问答 → 不归档
    return False


def build_archive_entry(agent: str, info: dict, topic: str, session_id: str, cwd: str) -> str:
    """构建归档条目"""
    now = datetime.now()
    label = AGENT_LABELS.get(agent, agent)
    date_str = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%Y-%m-%d %H:%M:%S")
    
    # 提取完成事项
    completed = []
    if info.get("files_changed", []):
        files = list(info.get("files_changed", []))[:10]
        completed.append(f"改了 {len(info['files_changed'])} 个文件: {', '.join(os.path.basename(f) for f in files[:5])}")
    if info["commands_run"]:
        completed.append(f"跑了 {info['tool_calls']} 次工具调用")
    if topic:
        completed.insert(0, topic)
    if not completed:
        completed.append("(会话内容自动提取)")
    
    # 涉及文件
    files_section = "\n".join(f"- {f}" for f in list(info.get("files_changed", []))[:10]) or "- (无)"
    
    # 最后一条用户消息
    user_msg = info["last_user_msg"][:100] if info["last_user_msg"] else "(未提取到)"
    
    entry = f"""
## {date_str} | {label} | {topic or '会话归档'}

**Agent**: {agent}
**时间**: {time_str}
**Session ID**: {session_id or '(未知)'}
**终端**: {label}

### 完成事项
"""
    for item in completed:
        entry += f"- {item}\n"
    
    entry += f"""
### 关键决策/新规则
- (自动归档，如有新规则请AI手动补充)

### 涉及文件
{files_section}

### 待办/未完成
- (自动归档，如有待办请AI手动补充)

### 给其他 Agent 的备注
- 上次会话最后用户消息: {user_msg}
- (如有需要其他agent跟进的事项，请AI手动补充)
"""
    return entry


def append_to_archive(entry: str) -> bool:
    """追加到 shared-session-archive.md，用文件锁"""
    try:
        # 确保目录存在
        ARCHIVE_FILE.parent.mkdir(parents=True, exist_ok=True)
        
        # 用 mem_lock 的 atomic_append
        sys.path.insert(0, str(SCRIPTS_DIR))
        try:
            from mem_lock import atomic_append
            atomic_append(str(ARCHIVE_FILE), entry)
        except ImportError:
            # fallback: 直接追加
            with open(ARCHIVE_FILE, "a", encoding="utf-8") as f:
                f.write(entry)
        
        return True
    except Exception as e:
        sys.stderr.write(f"[pre_exit_archive] 追加归档失败: {e}\n")
        return False


def main():
    parser = argparse.ArgumentParser(description="结束对话前置归档")
    parser.add_argument("--agent", required=True, help="Agent标识")
    parser.add_argument("--transcript", default="", help="transcript/jsonl文件路径")
    parser.add_argument("--session-id", default="", help="会话ID")
    parser.add_argument("--cwd", default="", help="工作目录")
    parser.add_argument("--topic", default="", help="会话主题（手动指定）")
    parser.add_argument("--force", action="store_true", help="强制归档（跳过判断）")
    args = parser.parse_args()
    
    # 扫描 transcript
    info = scan_transcript(args.transcript)
    
    # 判断是否值得归档
    if not args.force and not is_worth_archiving(info, args.topic):
        sys.stderr.write(f"[pre_exit_archive] 跳过归档：纯问答，无实质性工作\n")
        return 0
    
    # 构建归档条目
    entry = build_archive_entry(args.agent, info, args.topic, args.session_id, args.cwd)
    
    # 追加到归档文件
    if append_to_archive(entry):
        sys.stderr.write(f"[pre_exit_archive] ✅ 已归档到 shared-session-archive.md\n")
        
        # 同时写入 Obsidian 知识沉淀（如果值得）
        # 这里只写归档条目，Obsidian 的详细知识沉淀由 AI 手动判断后写
        
        return 0
    else:
        sys.stderr.write(f"[pre_exit_archive] ❌ 归档失败，但不阻断退出\n")
        return 0  # 返回0，不阻断退出


if __name__ == "__main__":
    sys.exit(main())
