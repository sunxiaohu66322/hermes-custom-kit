#!/usr/bin/env python3
"""纠偏监督cronjob脚本 — 周期性检查Agent是否跑偏。

读取plugin写入的JSONL指标文件，做规则判断+LLM语义判断。
输出到stdout（cronjob会注入到prompt）。

用法：
  python3 course_correct_monitor.py [--session-id SID] [--no-llm]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

# Hermes home
HERMES_HOME = Path(os.environ.get("HERMES_HOME", "") or Path.home() / ".hermes").resolve()
METRICS_DIR = HERMES_HOME / "course-correct" / "metrics"
STATE_DIR = HERMES_HOME / "course-correct"

# MiniMax API配置（从环境变量读取）
MINIMAX_API_KEY = os.environ.get("MINIMAX_API_KEY", "")
MINIMAX_BASE_URL = os.environ.get("MINIMAX_BASE_URL", "https://api.minimaxi.com/v1/chat/completions")
MINIMAX_MODEL = os.environ.get("MINIMAX_MODEL", "MiniMax-M2.7-highspeed")

# 跑偏判断阈值
MAX_TOOL_CALLS = 30
MAX_SAME_FILE_MODS = 5
MAX_SERVICE_RESTARTS = 3
MAX_ERRORS_SAME = 3


def find_active_sessions() -> List[Path]:
    """找到所有活跃会话的JSONL文件。"""
    if not METRICS_DIR.exists():
        return []
    files = []
    for f in METRICS_DIR.glob("session_*.jsonl"):
        # 检查文件是否在最近30分钟内有写入
        try:
            mtime = f.stat().st_mtime
            if time.time() - mtime < 1800:  # 30分钟内
                files.append(f)
        except Exception:
            pass
    return files


def parse_session_metrics(session_file: Path) -> Dict[str, Any]:
    """解析会话的JSONL文件，提取指标。"""
    metrics = {
        "session_id": session_file.stem.replace("session_", ""),
        "tool_calls_total": 0,
        "tool_calls_last_5min": 0,
        "tools_used": {},
        "files_modified": {},
        "commands_executed": [],
        "errors": [],
        "session_start": None,
        "session_end": None,
        "recent_records": [],  # 最近5分钟的记录摘要
    }

    now = datetime.now(timezone.utc)
    five_min_ago = now - timedelta(minutes=5)

    try:
        with open(session_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue

                ts_str = record.get("ts", "")
                try:
                    ts = datetime.fromisoformat(ts_str)
                    if ts.tzinfo is None:
                        ts = ts.replace(tzinfo=timezone.utc)
                except (ValueError, TypeError):
                    ts = now

                event = record.get("event", "")
                if event == "session_start":
                    metrics["session_start"] = ts_str
                    continue
                if event == "session_end":
                    metrics["session_end"] = ts_str
                    continue

                tool = record.get("tool", "unknown")
                metrics["tool_calls_total"] += 1
                metrics["tools_used"][tool] = metrics["tools_used"].get(tool, 0) + 1

                if ts >= five_min_ago:
                    metrics["tool_calls_last_5min"] += 1
                    metrics["recent_records"].append({
                        "tool": tool,
                        "command": record.get("command", ""),
                        "file_path": record.get("file_path", ""),
                        "url": record.get("url", ""),
                    })

                # 文件修改统计
                file_path = record.get("file_path", "")
                if file_path:
                    metrics["files_modified"][file_path] = metrics["files_modified"].get(file_path, 0) + 1

                # 命令记录
                cmd = record.get("command", "")
                if cmd:
                    metrics["commands_executed"].append(cmd[:200])

    except Exception as exc:
        metrics["parse_error"] = str(exc)

    return metrics


def rule_based_check(metrics: Dict[str, Any]) -> List[Dict[str, Any]]:
    """规则判断：检查是否触发跑偏信号。"""
    signals = []

    # 1. 工具调用总数超限
    if metrics["tool_calls_total"] >= MAX_TOOL_CALLS:
        signals.append({
            "type": "budget_exceeded",
            "severity": "high",
            "detail": f"工具调用{metrics['tool_calls_total']}次，超过预算{MAX_TOOL_CALLS}次",
        })

    # 2. 同一文件修改次数过多
    for file_path, count in metrics["files_modified"].items():
        if count >= MAX_SAME_FILE_MODS:
            signals.append({
                "type": "file_mod_drift",
                "severity": "high",
                "detail": f"文件{file_path}被修改{count}次",
            })

    # 3. 最近5分钟高频调用
    if metrics["tool_calls_last_5min"] >= 15:
        signals.append({
            "type": "high_frequency",
            "severity": "medium",
            "detail": f"最近5分钟{metrics['tool_calls_last_5min']}次工具调用",
        })

    # 4. 服务重启检测（terminal中包含restart/start/service等命令多次）
    restart_count = 0
    for cmd in metrics["commands_executed"]:
        if any(kw in cmd.lower() for kw in ["systemctl restart", "service restart", "start_svc", "taskkill"]):
            restart_count += 1
    if restart_count >= MAX_SERVICE_RESTARTS:
        signals.append({
            "type": "service_restart_loop",
            "severity": "high",
            "detail": f"服务重启/杀进程{restart_count}次",
        })

    return signals


def llm_semantic_check(metrics: Dict[str, Any], signals: List[Dict[str, Any]]) -> Optional[str]:
    """调用MiniMax LLM做语义判断：Agent是否跑偏？"""
    if not MINIMAX_API_KEY:
        return "[LLM不可用: MINIMAX_API_KEY未设置]"

    # 读取原始任务意图
    session_id = metrics["session_id"]
    goal_file = STATE_DIR / f"goal_{session_id}.txt"
    original_goal = ""
    if goal_file.exists():
        try:
            original_goal = goal_file.read_text(encoding="utf-8").strip()
        except Exception:
            pass

    if not original_goal:
        original_goal = "（未设置原始任务意图，无法做语义判断）"

    # 构造LLM输入
    recent_ops = []
    for r in metrics["recent_records"][-20:]:  # 最近20条操作
        parts = [f"工具:{r['tool']}"]
        if r.get("command"):
            parts.append(f"命令:{r['command'][:100]}")
        if r.get("file_path"):
            parts.append(f"文件:{r['file_path']}")
        if r.get("url"):
            parts.append(f"URL:{r['url'][:100]}")
        recent_ops.append(" | ".join(parts))

    # 文件修改统计
    file_mods = []
    for fp, count in sorted(metrics["files_modified"].items(), key=lambda x: -x[1])[:10]:
        file_mods.append(f"{fp}: {count}次")

    # 规则信号
    signal_descs = [f"[{s['severity']}] {s['detail']}" for s in signals]

    prompt = f"""你是纠偏监督者。分析以下AI Agent的执行指标，判断是否跑偏。

## 原始任务意图
{original_goal}

## 执行指标
- 总工具调用: {metrics['tool_calls_total']}次
- 最近5分钟调用: {metrics['tool_calls_last_5min']}次
- 修改文件数: {len(metrics['files_modified'])}

## 文件修改统计
{chr(10).join(file_mods) if file_mods else '无文件修改'}

## 最近操作
{chr(10).join(recent_ops) if recent_ops else '无最近操作'}

## 规则检测信号
{chr(10).join(signal_descs) if signal_descs else '无信号触发'}

## 判断要求
1. Agent是否偏离了原始任务意图？如果是，具体哪里偏离？
2. 是否陷入循环或沉没成本陷阱？
3. 建议：最多3条具体可操作的建议

输出格式：
DRIFT: YES/NO
DIAGNOSIS: [一句话根因]
RECOMMENDATION: [1-3条建议]
CONFIDENCE: HIGH/MEDIUM/LOW"""

    # 调用MiniMax API
    try:
        import urllib.request
        import urllib.error

        payload = json.dumps({
            "model": MINIMAX_MODEL,
            "messages": [
                {"role": "system", "content": "你是AI Agent纠偏监督者，专门检测Agent执行跑偏。简洁回答。"},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.3,
            "max_tokens": 500,
        }).encode("utf-8")

        req = urllib.request.Request(
            MINIMAX_BASE_URL,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {MINIMAX_API_KEY}",
            },
        )

        with urllib.request.urlopen(req, timeout=30) as resp:
            result = json.loads(resp.read().decode("utf-8"))

        content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
        return content.strip() if content else "[LLM返回空]"

    except Exception as exc:
        return f"[LLM调用失败: {exc}]"


def main():
    parser = argparse.ArgumentParser(description="纠偏监督cronjob脚本")
    parser.add_argument("--session-id", help="指定会话ID（默认检查所有活跃会话）")
    parser.add_argument("--no-llm", action="store_true", help="跳过LLM语义判断")
    args = parser.parse_args()

    # 找活跃会话
    if args.session_id:
        session_file = METRICS_DIR / f"session_{args.session_id}.jsonl"
        active_sessions = [session_file] if session_file.exists() else []
    else:
        active_sessions = find_active_sessions()

    if not active_sessions:
        print(json.dumps({"status": "no_active_sessions"}, ensure_ascii=False))
        return

    output = {
        "check_time": datetime.now(timezone.utc).isoformat(),
        "sessions": [],
    }

    for session_file in active_sessions:
        metrics = parse_session_metrics(session_file)
        signals = rule_based_check(metrics)

        session_result = {
            "session_id": metrics["session_id"],
            "tool_calls_total": metrics["tool_calls_total"],
            "tool_calls_last_5min": metrics["tool_calls_last_5min"],
            "files_modified_count": len(metrics["files_modified"]),
            "signals": signals,
            "drift_detected": len(signals) > 0,
        }

        # 如果规则触发且未禁用LLM，做语义判断
        if signals and not args.no_llm:
            llm_result = llm_semantic_check(metrics, signals)
            session_result["llm_judgment"] = llm_result

        output["sessions"].append(session_result)

    # 输出JSON（cronjob会注入到prompt）
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
