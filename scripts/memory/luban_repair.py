#!/usr/bin/env python3
"""
鲁班维修模块 — Sentinel Hub v2 子模块

职责:
  封装 Claude Code CLI(鲁班)调用,提供"服务异常自动维修"能力。
  哨兵发现服务异常时 → 调 repair_service() → 鲁班全自动诊断+修复 → 记录历史。
  3次失败升级 Telegram(由 hub_v2.py 主逻辑控制)。

调用方式(本模块被 hub_v2.py 导入使用):
  from luban_repair import repair_service, get_repair_history, get_repair_stats
  result = repair_service("Hermes Gateway", "Connection refused", "log片段...")

设计原则:
  - 单文件可独立测试 (python3 luban_repair.py --test)
  - 失败不影响主流程 (任何异常都捕获并返回 status=failed)
  - 完整审计 (每次维修存独立日志文件 + 历史JSON)
  - 鲁班有完整权限 (sudo免密 + Bash(*) + Write/Edit)
"""

import os
import sys
import json
import time
import uuid
import logging
import subprocess
import argparse
from pathlib import Path
from datetime import datetime
from typing import Any, Dict, List, Optional

# ─── 路径配置 ────────────────────────────────────────────────────────────────
HUB_DIR = Path(__file__).parent
LOG_DIR = HUB_DIR / "logs"
REPAIR_LOGS_DIR = HUB_DIR / "repair_logs"           # 每次维修的完整日志
REPAIR_HISTORY_PATH = HUB_DIR / "repair_history.json"  # 维修历史索引
LOG_PATH = LOG_DIR / "luban_repair.log"

# 鲁班二进制(101节点)
LUBAN_BIN = "/usr/local/bin/claude"
# 单次维修超时(秒) —— 鲁班重活儿,给足时间
REPAIR_TIMEOUT = 180
# 鲁班最大轮次(防止死循环) —— claude --print 默认 max-turns 25
LUBAN_MAX_TURNS = 20

LOG_DIR.mkdir(parents=True, exist_ok=True)
REPAIR_LOGS_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_PATH, encoding="utf-8"),
        logging.StreamHandler()
    ]
)
log = logging.getLogger("luban-repair")


# ─── 鲁班维修提示词模板 ─────────────────────────────────────────────────────
REPAIR_PROMPT_TEMPLATE = """你是鲁班(Claude Code),六智能体之一,运行在101节点(Ubuntu 22.04,simon用户,sudo免密)。
当前任务是: 哨兵发现服务异常,你被调来维修。

## 主人画像
Simon(孙小虎),中文沟通,电商创业者,12个抖音矩阵店(家具类目)。
偏好: 要结果不要分析; 改东西前先列方案; 不碰已调好的东西; 修完必须自测。

## 服务异常信息
- 服务名: {service_name}
- 错误描述: {error_info}
- 最近日志片段:
```
{log_snippet}
```

## 你的任务
1. **诊断**: 用 `systemctl status`、`journalctl -u`、`tail -f 日志文件` 等手段找出根因
2. **修复**: 直接动手修(配置错了改配置/进程挂了重启/依赖缺了装依赖)
3. **验证**: 修完必须用 `systemctl is-active` + `curl` 探活确认服务恢复
4. **汇报**: 用一段话总结"根因是什么/做了什么/现在状态如何"

## 权限与约束
- 你有完整 sudo 权限(Bash(*) 已开)
- 你可以读写任何文件(Read/Write/Edit 已开)
- 你可以用 MCP 工具(codegraph 搜索代码)
- **禁止**: 删除主人的数据/改已调好的服务配置/重启整台机器
- **禁止**: 改动 sentinel-hub-v2 自己的代码(那是哨兵,改了等于自残)
- **禁止**: 修改 ~/.claude/ 目录下的鲁班配置(那是你自己的脑子和权限)

## 当前节点信息
- 节点: 101 (192.168.0.101) Ubuntu 22.04
- 用户: simon (sudo免密)
- 主服务目录: /home/simon/.hermes/
- 主服务列表: hermes-gateway, hermes-web-ui, sentinel-hub-v2(9123), sentinel-hub(9120)
- 跨节点: 102(Windows 工作站)、103(本机哨兵主控) 通过 SSH 访问

## 输出要求
完成后用以下格式总结(放在回复末尾):

=== 维修结果 ===
状态: [成功|失败|部分成功]
根因: [一句话说明]
操作: [简述做了什么]
当前状态: [服务现在是否正常,探活结果]
修改文件: [列出修改的文件路径,没有就写"无"]
执行命令: [列出关键命令,3条以内]
================

开始维修。
"""


# ─── 工具函数 ────────────────────────────────────────────────────────────────
def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _gen_repair_id() -> str:
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    short_uuid = uuid.uuid4().hex[:6]
    return f"repair-{ts}-{short_uuid}"


def safe_read_json(path: Path, default: Any = None) -> Any:
    try:
        if not path.exists():
            return default
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        log.warning(f"读取 JSON 失败 {path}: {e}")
        return default


def safe_write_json(path: Path, data: Any) -> bool:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        tmp.replace(path)
        return True
    except Exception as e:
        log.error(f"写入 JSON 失败 {path}: {e}")
        return False


# ─── 维修历史读写 ────────────────────────────────────────────────────────────
def _load_history() -> Dict:
    data = safe_read_json(REPAIR_HISTORY_PATH, default=None)
    if not data or "repairs" not in data:
        return {"repairs": [], "total": 0, "success_count": 0, "failed_count": 0}
    return data


def _save_history(data: Dict) -> bool:
    return safe_write_json(REPAIR_HISTORY_PATH, data)


def _append_history(record: Dict) -> bool:
    """追加一条维修记录到历史JSON,同时更新统计"""
    data = _load_history()
    data["repairs"].append(record)
    data["total"] = len(data["repairs"])
    # 重新统计
    data["success_count"] = sum(1 for r in data["repairs"] if r.get("status") == "success")
    data["failed_count"] = sum(1 for r in data["repairs"] if r.get("status") == "failed")
    # 保留最近200条,防止无限增长
    if len(data["repairs"]) > 200:
        data["repairs"] = data["repairs"][-200:]
        data["total"] = len(data["repairs"])
        data["success_count"] = sum(1 for r in data["repairs"] if r.get("status") == "success")
        data["failed_count"] = sum(1 for r in data["repairs"] if r.get("status") == "failed")
    return _save_history(data)


# ─── 鲁班调用核心 ────────────────────────────────────────────────────────────
def _build_prompt(service_name: str, error_info: str, log_snippet: str) -> str:
    """构造鲁班维修提示词"""
    return REPAIR_PROMPT_TEMPLATE.format(
        service_name=service_name or "未知服务",
        error_info=error_info or "无错误描述",
        log_snippet=(log_snippet or "无日志片段")[:3000],  # 截断防止超长
    )


def _parse_luban_response(stdout: str) -> Dict:
    """解析鲁班输出,提取维修结果摘要。
    claude --print --output-format json 返回 JSON,含 result/num_turns/session_id。
    但若 claude 没装 json 模式或异常,则 stdout 是纯文本,也要兼容。
    """
    parsed = {
        "luban_response": "",
        "num_turns": 0,
        "session_id": "",
        "status": "unknown",
        "files_modified": [],
        "commands_run": [],
        "root_cause": "",
        "actions": "",
        "current_state": "",
    }
    # 先尝试 JSON 解析
    try:
        obj = json.loads(stdout)
        if isinstance(obj, dict):
            parsed["luban_response"] = obj.get("result", "") or stdout
            parsed["num_turns"] = obj.get("num_turns", 0)
            parsed["session_id"] = obj.get("session_id", "")
    except json.JSONDecodeError:
        # 纯文本模式
        parsed["luban_response"] = stdout

    # 从回复末尾解析"=== 维修结果 ==="块
    text = parsed["luban_response"]
    if "=== 维修结果 ===" in text:
        try:
            block = text.split("=== 维修结果 ===", 1)[1].split("===", 1)[0]
            for line in block.split("\n"):
                line = line.strip()
                if line.startswith("状态:"):
                    s = line.split(":", 1)[1].strip()
                    if "成功" in s and "失败" not in s and "部分" not in s:
                        parsed["status"] = "success"
                    elif "部分" in s:
                        parsed["status"] = "partial"
                    elif "失败" in s:
                        parsed["status"] = "failed"
                    else:
                        parsed["status"] = "unknown"
                elif line.startswith("根因:"):
                    parsed["root_cause"] = line.split(":", 1)[1].strip()
                elif line.startswith("操作:"):
                    parsed["actions"] = line.split(":", 1)[1].strip()
                elif line.startswith("当前状态:"):
                    parsed["current_state"] = line.split(":", 1)[1].strip()
                elif line.startswith("修改文件:"):
                    files_str = line.split(":", 1)[1].strip()
                    if files_str and files_str != "无":
                        parsed["files_modified"] = [f.strip() for f in files_str.split(",") if f.strip()]
                elif line.startswith("执行命令:"):
                    cmds_str = line.split(":", 1)[1].strip()
                    if cmds_str:
                        parsed["commands_run"] = [c.strip() for c in cmds_str.split(",") if c.strip()]
        except Exception as e:
            log.warning(f"解析维修结果块失败: {e}")

    return parsed


def _call_luban(prompt: str, timeout: int = REPAIR_TIMEOUT) -> Dict:
    """调用 claude CLI,返回 {stdout, stderr, returncode, duration_sec, timed_out}"""
    start = time.time()
    cmd = [
        LUBAN_BIN,
        "--print",                          # 非交互模式
        "--dangerously-skip-permissions",   # 跳过权限确认(鲁班已配置)
        "--max-turns", str(LUBAN_MAX_TURNS),
        "--output-format", "text",          # 用 text 兼容性更好(JSON 模式偶尔有 bug)
        prompt,
    ]
    log.info(f"调用鲁班: timeout={timeout}s, max_turns={LUBAN_MAX_TURNS}")
    try:
        r = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding="utf-8",
            errors="replace",
            cwd=str(Path.home()),  # 在 home 目录执行,避免路径问题
            stdin=subprocess.DEVNULL,  # 关键: 必须显式断开 stdin,否则 claude CLI 会等 stdin 3秒警告后继续卡住
        )
        duration = round(time.time() - start, 2)
        log.info(f"鲁班返回: rc={r.returncode}, duration={duration}s, stdout={len(r.stdout)}B")
        return {
            "stdout": r.stdout,
            "stderr": r.stderr,
            "returncode": r.returncode,
            "duration_sec": duration,
            "timed_out": False,
        }
    except subprocess.TimeoutExpired:
        duration = round(time.time() - start, 2)
        log.warning(f"鲁班超时({timeout}s),强制终止")
        return {
            "stdout": "",
            "stderr": f"timeout after {timeout}s",
            "returncode": 124,
            "duration_sec": duration,
            "timed_out": True,
        }
    except Exception as e:
        duration = round(time.time() - start, 2)
        log.error(f"调用鲁班异常: {e}")
        return {
            "stdout": "",
            "stderr": str(e),
            "returncode": 1,
            "duration_sec": duration,
            "timed_out": False,
        }


# ─── 主接口: 触发维修 ────────────────────────────────────────────────────────
def repair_service(service_name: str, error_info: str = "", log_snippet: str = "",
                   timeout: int = REPAIR_TIMEOUT) -> Dict:
    """对指定服务触发鲁班维修。

    参数:
      service_name: 服务名(必须,如 "Hermes Gateway")
      error_info: 错误描述(可选,如 "Connection refused")
      log_snippet: 日志片段(可选,最多3000字符)
      timeout: 超时秒数(默认180)

    返回:
      {
        "id": "repair-...",
        "service": "...",
        "status": "success|failed|partial|timeout|error",
        "root_cause": "...",
        "actions": "...",
        "current_state": "...",
        "files_modified": [...],
        "commands_run": [...],
        "luban_response": "...",  # 完整回复
        "started_at": "...",
        "finished_at": "...",
        "duration_sec": 90.5,
        "log_file": "/path/to/repair_logs/repair-xxx.log",
      }
    """
    repair_id = _gen_repair_id()
    log_file = REPAIR_LOGS_DIR / f"{repair_id}.log"
    started_at = _now()
    start_ts = time.time()

    log.info(f"=== 维修开始 {repair_id} === 服务={service_name} 错误={error_info[:100]}")

    # 1. 构造提示词
    prompt = _build_prompt(service_name, error_info, log_snippet)

    # 2. 调鲁班
    call_result = _call_luban(prompt, timeout=timeout)

    # 3. 解析回复
    parsed = _parse_luban_response(call_result["stdout"])

    # 4. 确定最终状态
    if call_result["timed_out"]:
        status = "timeout"
    elif call_result["returncode"] != 0 and not parsed["luban_response"]:
        status = "error"
    else:
        status = parsed["status"] if parsed["status"] != "unknown" else "unknown"

    finished_at = _now()
    duration_sec = round(time.time() - start_ts, 2)

    # 5. 构造完整记录
    record = {
        "id": repair_id,
        "service": service_name,
        "error_info": error_info,
        "started_at": started_at,
        "finished_at": finished_at,
        "duration_sec": duration_sec,
        "status": status,
        "root_cause": parsed["root_cause"],
        "actions": parsed["actions"],
        "current_state": parsed["current_state"],
        "files_modified": parsed["files_modified"],
        "commands_run": parsed["commands_run"],
        "luban_response": parsed["luban_response"][:10000],  # 截断防止历史过大
        "num_turns": parsed["num_turns"],
        "session_id": parsed["session_id"],
        "returncode": call_result["returncode"],
        "timed_out": call_result["timed_out"],
        "log_file": str(log_file),
    }

    # 6. 写独立日志文件(完整 stdout + stderr)
    try:
        log_content = f"""=== 鲁班维修日志 {repair_id} ===
服务: {service_name}
错误: {error_info}
开始: {started_at}
结束: {finished_at}
耗时: {duration_sec}s
状态: {status}
超时: {call_result['timed_out']}
返回码: {call_result['returncode']}

=== 鲁班完整回复 ===
{call_result['stdout']}

=== stderr ===
{call_result['stderr']}
"""
        log_file.write_text(log_content, encoding="utf-8")
    except Exception as e:
        log.warning(f"写维修日志文件失败: {e}")

    # 7. 追加到历史JSON
    _append_history(record)
    log.info(f"=== 维修结束 {repair_id} === 状态={status} 耗时={duration_sec}s")

    return record


# ─── 历史查询接口 ────────────────────────────────────────────────────────────
def get_repair_history(limit: int = 20, service: str = None) -> Dict:
    """查询维修历史,返回最近 limit 条(可按服务过滤)"""
    data = _load_history()
    repairs = data.get("repairs", [])
    if service:
        repairs = [r for r in repairs if r.get("service") == service]
    # 倒序(最新在前),取 limit 条
    repairs_sorted = sorted(repairs, key=lambda r: r.get("started_at", ""), reverse=True)[:limit]
    # 不返回完整 luban_response(太长),只返回摘要字段
    slim = []
    for r in repairs_sorted:
        slim.append({
            "id": r.get("id"),
            "service": r.get("service"),
            "started_at": r.get("started_at"),
            "finished_at": r.get("finished_at"),
            "duration_sec": r.get("duration_sec"),
            "status": r.get("status"),
            "root_cause": r.get("root_cause", "")[:200],
            "actions": r.get("actions", "")[:200],
            "current_state": r.get("current_state", "")[:200],
            "files_modified": r.get("files_modified", []),
            "commands_run": r.get("commands_run", []),
            "timed_out": r.get("timed_out", False),
        })
    return {
        "total": data.get("total", 0),
        "success_count": data.get("success_count", 0),
        "failed_count": data.get("failed_count", 0),
        "returned": len(slim),
        "repairs": slim,
    }


def get_repair_detail(repair_id: str) -> Optional[Dict]:
    """查询单条维修记录的完整详情(含 luban_response 全文)"""
    data = _load_history()
    for r in data.get("repairs", []):
        if r.get("id") == repair_id:
            return r
    return None


def get_repair_stats() -> Dict:
    """返回维修统计"""
    data = _load_history()
    repairs = data.get("repairs", [])
    today = datetime.now().strftime("%Y-%m-%d")
    today_repairs = [r for r in repairs if r.get("started_at", "").startswith(today)]
    # 按服务聚合
    by_service = {}
    for r in repairs:
        svc = r.get("service", "unknown")
        if svc not in by_service:
            by_service[svc] = {"total": 0, "success": 0, "failed": 0}
        by_service[svc]["total"] += 1
        if r.get("status") == "success":
            by_service[svc]["success"] += 1
        elif r.get("status") in ("failed", "error", "timeout"):
            by_service[svc]["failed"] += 1
    # 最近一次维修
    latest = None
    if repairs:
        last = repairs[-1]
        latest = {
            "id": last.get("id"),
            "service": last.get("service"),
            "started_at": last.get("started_at"),
            "status": last.get("status"),
        }
    return {
        "total": len(repairs),
        "success_count": data.get("success_count", 0),
        "failed_count": data.get("failed_count", 0),
        "today_count": len(today_repairs),
        "by_service": by_service,
        "latest": latest,
        "history_path": str(REPAIR_HISTORY_PATH),
    }


def get_recent_failures(service: str = None, hours: int = 24) -> List[Dict]:
    """查询最近N小时内某服务的失败维修(供 hub_v2.py 判断3次失败升级Telegram用)"""
    data = _load_history()
    repairs = data.get("repairs", [])
    cutoff = time.time() - hours * 3600
    failures = []
    for r in repairs:
        # 时间过滤
        started = r.get("started_at", "")
        try:
            ts = datetime.strptime(started, "%Y-%m-%d %H:%M:%S").timestamp()
            if ts < cutoff:
                continue
        except Exception:
            continue
        # 服务过滤
        if service and r.get("service") != service:
            continue
        # 状态过滤
        if r.get("status") in ("failed", "error", "timeout"):
            failures.append({
                "id": r.get("id"),
                "service": r.get("service"),
                "started_at": r.get("started_at"),
                "status": r.get("status"),
                "root_cause": r.get("root_cause", ""),
            })
    return failures


# ─── 自测入口 ────────────────────────────────────────────────────────────────
def _self_test() -> int:
    """自测: 不实际调鲁班,只验证模块加载和历史读写"""
    log.info("=== luban_repair.py 自测 ===")
    log.info(f"LUBAN_BIN = {LUBAN_BIN} (存在: {Path(LUBAN_BIN).exists()})")
    log.info(f"REPAIR_HISTORY_PATH = {REPAIR_HISTORY_PATH}")
    log.info(f"REPAIR_LOGS_DIR = {REPAIR_LOGS_DIR}")

    # 测试1: 检查鲁班二进制
    if not Path(LUBAN_BIN).exists():
        log.error(f"✗ 鲁班二进制不存在: {LUBAN_BIN}")
        return 1
    log.info("✓ 鲁班二进制存在")

    # 测试2: 检查 claude --version
    try:
        r = subprocess.run([LUBAN_BIN, "--version"], capture_output=True, text=True, timeout=10)
        log.info(f"✓ claude --version: {r.stdout.strip()}")
    except Exception as e:
        log.error(f"✗ claude --version 失败: {e}")
        return 1

    # 测试3: 历史读写
    test_record = {
        "id": "test-" + uuid.uuid4().hex[:8],
        "service": "测试服务",
        "error_info": "测试错误",
        "started_at": _now(),
        "finished_at": _now(),
        "duration_sec": 0.1,
        "status": "success",
        "root_cause": "自测",
        "actions": "自测",
        "current_state": "自测",
        "files_modified": [],
        "commands_run": [],
        "luban_response": "自测",
        "timed_out": False,
        "log_file": "",
    }
    ok = _append_history(test_record)
    if not ok:
        log.error("✗ 写入历史失败")
        return 1
    log.info("✓ 历史读写正常")

    # 测试4: 查询统计
    stats = get_repair_stats()
    log.info(f"✓ 统计: total={stats['total']} success={stats['success_count']} failed={stats['failed_count']}")

    # 测试5: 提示词构造
    prompt = _build_prompt("测试服务", "测试错误", "测试日志")
    if "测试服务" in prompt and "测试错误" in prompt:
        log.info("✓ 提示词构造正常")
    else:
        log.error("✗ 提示词构造异常")
        return 1

    log.info("=== 自测全部通过 ===")
    log.info("提示: 实际维修测试请用 --repair-service <服务名> 触发")
    return 0


def _real_repair_test(service_name: str, error_info: str = "手动触发测试维修") -> int:
    """实际调鲁班跑一次维修(用于端到端验证)"""
    log.info(f"=== 实际维修测试: {service_name} ===")
    result = repair_service(service_name, error_info, "")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("status") in ("success", "partial") else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="鲁班维修模块")
    parser.add_argument("--test", action="store_true", help="自测(不调鲁班)")
    parser.add_argument("--repair-service", help="实际触发维修(服务名)")
    parser.add_argument("--error", default="手动触发测试", help="错误描述")
    parser.add_argument("--history", type=int, help="查看最近N条历史")
    parser.add_argument("--stats", action="store_true", help="查看统计")
    args = parser.parse_args()

    if args.test:
        sys.exit(_self_test())
    elif args.repair_service:
        sys.exit(_real_repair_test(args.repair_service, args.error))
    elif args.history:
        h = get_repair_history(limit=args.history)
        print(json.dumps(h, ensure_ascii=False, indent=2))
    elif args.stats:
        s = get_repair_stats()
        print(json.dumps(s, ensure_ascii=False, indent=2))
    else:
        parser.print_help()
