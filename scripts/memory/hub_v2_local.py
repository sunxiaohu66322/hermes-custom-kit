#!/usr/bin/env python3
"""
Sentinel Hub v2 — 9121 新哨兵主入口(Flask 版,兼容系统Python环境)

四标签页架构:
1. 项目代码监控 (复用 project_inventory.json + project-status 报告)
2. 服务运行监控 (代理 9120 旧哨兵 /api/monitors)
3. Coding Agent 监控 (读 agent_test_state.json)
4. 经验胶囊监控 (SSH 103 读 I:\\.hermes\\memories\\)

关键原则:
- 不动旧 9120 哨兵
- 复用已有数据源,不重复采集
- 失败不影响主流程(单项出错不影响其他)
- 用 Flask(系统已装)+ requests,不依赖新包
"""

import os
import sys
import json
import time
import logging
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Any, Dict, List, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed, TimeoutError as FuturesTimeoutError

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import requests
import yaml
import threading

# ─── 鲁班维修模块(动态导入,失败降级) ─────────────────────────────────────────
try:
    # 同目录下的 luban_repair.py,提供 repair_service/get_repair_history 等
    sys.path.insert(0, str(Path(__file__).parent))
    from luban_repair import (
        repair_service as _luban_repair_service,
        get_repair_history as _luban_get_history,
        get_repair_stats as _luban_get_stats,
        get_repair_detail as _luban_get_detail,
        get_recent_failures as _luban_get_recent_failures,
    )
    LUBAN_AVAILABLE = True
    print(f"[hub_v2] ✓ 鲁班维修模块加载成功", flush=True)
except Exception as _e:
    LUBAN_AVAILABLE = False
    print(f"[hub_v2] ✗ 鲁班维修模块加载失败(降级模式): {_e}", flush=True)
    _luban_repair_service = None
    _luban_get_history = None
    _luban_get_stats = None
    _luban_get_detail = None
    _luban_get_recent_failures = None

# ─── 路径配置 ────────────────────────────────────────────────────────────────
HUB_DIR = Path(__file__).parent
STATIC_DIR = HUB_DIR / "static"
CONFIG_PATH = HUB_DIR / "config_v2.yaml"
LOG_DIR = HUB_DIR / "logs"
LOG_PATH = LOG_DIR / "hub_v2.log"

# 复用第一二期产出的数据文件
PROJECT_INVENTORY = Path("/home/simon/.hermes/scripts/memory/project_inventory.json")
PROJECT_STATUS_DIR = Path("/home/simon/.hermes/memories")  # project-status-*.md 在这
SENTINEL_V1_DIR = Path("/home/simon/.hermes/sentinel-hub")  # 旧 9120 在这
SENTINEL_V2_DIR = Path("/home/simon/.hermes/sentinel-hub-v2")  # 第一二期脚本在这
METADATA_DIR = HUB_DIR / "metadata"  # 服务/项目元信息JSON(从OBS同步)
SERVICE_META_PATH = METADATA_DIR / "service_metadata.json"
PROJECT_META_PATH = METADATA_DIR / "project_metadata.json"
ALERT_STATE_PATH = HUB_DIR / "alert_state.json"  # 告警状态(3次失败升级记录)

# 维修节流/失败计数(内存态,服务重启清零)
_repair_cooldown: Dict[str, float] = {}   # {service_name: last_repair_ts},5分钟节流
_repair_failures: Dict[str, int] = {}      # {service_name: consecutive_failures},3次升级
_repair_in_progress: Dict[str, bool] = {}  # {service_name: True},防止并发维修
REPAIR_COOLDOWN_SEC = 300   # 5分钟同一服务不重复维修
REPAIR_FAIL_THRESHOLD = 3   # 连续3次失败升级 Telegram

# 旧 9120 哨兵的 API
SENTINEL_V1_URL = "http://127.0.0.1:9120"

# 元信息缓存(5分钟刷新一次,避免每次请求都读文件)
_metadata_cache = {"service": None, "project": None, "ts": 0}
_META_CACHE_TTL = 300  # 5分钟

# 记忆库路径(在 103 节点)
MEMORY_DIR_REMOTE = "/home/simon/.hermes/memories"

LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_PATH, encoding="utf-8"),
        logging.StreamHandler()
    ]
)
log = logging.getLogger("sentinel-hub-v2")

# ─── 配置加载 ────────────────────────────────────────────────────────────────
DEFAULT_CONFIG = {
    "port": 9123,
    "host": "0.0.0.0",
    "ssh_103": ["ssh", "-i", "/home/simon/.ssh/id_ed25519", "Administrator@192.168.0.103"],
    "ssh_103_timeout": 10,
    # 服务分级: 核心/非核心
    "service_tier": {
        "core": [
            "Hermes Gateway",
            "Hermes Web UI (101)",
            "Hermes Web UI",
            "资产管理器",
            "记忆管家",
            "Cloudflare隧道",
            "Mihomo代理",
            "Nginx",
            "SSH隧道保活 (hermes-mcp-tunnel)",
            "Hermes双节点同步 (hermes-sync)",
            "103 SSH Server (sshd)",
            "102 SSH Server (sshd)",
            "Sentinel 哨兵",
            "Hermes Dashboard",
            "Hermes Monitor",
            "Port-Registry",
        ],
        "non_core": [
            "Redis",
            "CuteFile局网共享",
            "PCP代理",
            "xunfei-proxy",
            "PCP采集器",
            "PCP推理引擎",
            "PCP日志器",
            "Cockpit控制台",
            "Jellyfin 媒体服务器",
            "BookStack 知识库",
            "Uptime-Kuma 监控",
            "PlotPilot",
            "Kong API网关",
            "鸿蒙任务树v6",
            "任务树v8",
        ]
    },
    # 经验胶囊监控配置
    "memory_capsules": {
        "remote_path_103": "/home/simon/.hermes/memories",
        "agent_prefixes": {
            "hm": "Hermes (HM)",
            "cc": "Claude Code (CC, 鲁班)",
            "cx": "Codex (CX, 墨工)",
            "tr": "TRaE (TR, 泰拉)",
            "shared": "共享铁律",
        },
        "index_max_lines": 50,  # INDEX.md 硬上限
        "capsule_max_bytes": 800,  # 单条胶囊硬上限
    }
}


def load_config() -> dict:
    """加载配置,不存在则用默认配置创建"""
    if not CONFIG_PATH.exists():
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            yaml.dump(DEFAULT_CONFIG, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
        log.info(f"已创建默认配置: {CONFIG_PATH}")
        return DEFAULT_CONFIG
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    # 合并默认值
    merged = DEFAULT_CONFIG.copy()
    for k, v in cfg.items():
        if isinstance(v, dict) and isinstance(merged.get(k), dict):
            merged[k].update(v)
        else:
            merged[k] = v
    return merged


CONFIG = load_config()


# ─── 工具函数 ────────────────────────────────────────────────────────────────
def safe_read_json(path: Path, default: Any = None) -> Any:
    """安全读 JSON 文件 (自动处理 UTF-8/UTF-16 BOM)"""
    try:
        if not path.exists():
            return default
        # 先读字节检测 BOM 类型
        with open(path, "rb") as fb:
            raw = fb.read()
        if raw.startswith(b"\xef\xbb\xbf"):
            text = raw[3:].decode("utf-8", errors="replace")
        elif raw.startswith(b"\xff\xfe"):
            text = raw[2:].decode("utf-16-le", errors="replace")
        elif raw.startswith(b"\xfe\xff"):
            text = raw[2:].decode("utf-16-be", errors="replace")
        else:
            text = raw.decode("utf-8", errors="replace")
        return json.loads(text)
    except Exception as e:
        log.warning(f"读取 JSON 失败 {path}: {e}")
        return default


def safe_run(cmd: List[str], timeout: int = 10) -> tuple:
    """安全运行命令,返回 (returncode, stdout, stderr)"""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"
    except Exception as e:
        return 1, "", str(e)


# ─── 元信息加载(从 OBS 同步的服务/项目元数据) ─────────────────────────────────
def load_service_metadata() -> Dict[str, Dict]:
    """加载服务元信息,返回 {service_id: meta_dict} 映射。
    元信息含中文名/用途/位置/层级/保留建议,从OBS的 _服务元信息.json 同步。
    带5分钟缓存避免频繁读文件。"""
    now = time.time()
    if _metadata_cache["service"] and (now - _metadata_cache["ts"]) < _META_CACHE_TTL:
        return _metadata_cache["service"]

    data = safe_read_json(SERVICE_META_PATH, default={})
    if not data or "services" not in data:
        log.warning(f"服务元信息文件不存在或为空: {SERVICE_META_PATH}")
        return {}

    # 转 {id: meta} 映射
    mapping = {}
    for svc in data["services"]:
        sid = svc.get("id", "")
        if sid:
            mapping[sid] = svc
    _metadata_cache["service"] = mapping
    _metadata_cache["ts"] = now
    return mapping


def load_project_metadata() -> Dict[str, Dict]:
    """加载项目元信息,返回 {path: meta_dict} 映射。
    元信息含中文名/用途/层级/保留建议,从OBS的 _项目元信息.json 同步。"""
    now = time.time()
    if _metadata_cache["project"] and (now - _metadata_cache["ts"]) < _META_CACHE_TTL:
        return _metadata_cache["project"]

    data = safe_read_json(PROJECT_META_PATH, default={})
    if not data or "projects" not in data:
        log.warning(f"项目元信息文件不存在或为空: {PROJECT_META_PATH}")
        return {}

    # 转 {path: meta} 映射
    mapping = {}
    for proj in data["projects"]:
        p = proj.get("path", "")
        if p:
            mapping[p] = proj
    _metadata_cache["project"] = mapping
    # 注意:这里复用 _metadata_cache["ts"],所以 service 和 project 共享TTL
    return mapping


def refresh_metadata_cache() -> dict:
    """强制刷新元信息缓存(供 /api/metadata/refresh 调用)"""
    global _metadata_cache
    _metadata_cache = {"service": None, "project": None, "ts": 0}
    svc = load_service_metadata()
    proj = load_project_metadata()
    return {
        "service_count": len(svc),
        "project_count": len(proj),
        "refreshed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def ssh_103_run(cmd_str: str, timeout: int = 10) -> tuple:
    """SSH 到 103 执行命令"""
    full_cmd = CONFIG["ssh_103"] + [cmd_str]
    return safe_run(full_cmd, timeout=timeout)


# ─── 告警状态读写(3次失败升级Telegram) ────────────────────────────────────────
def _load_alerts() -> dict:
    """读取告警状态JSON"""
    data = safe_read_json(ALERT_STATE_PATH, default=None)
    if not data or "alerts" not in data:
        return {"alerts": [], "total": 0, "escalated": 0}
    return data


def _save_alerts(data: dict) -> bool:
    """写告警状态JSON"""
    try:
        ALERT_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = ALERT_STATE_PATH.with_suffix(ALERT_STATE_PATH.suffix + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        tmp.replace(ALERT_STATE_PATH)
        return True
    except Exception as e:
        log.error(f"写告警状态失败: {e}")
        return False


def _append_alert(service_name: str, alert_type: str, message: str,
                  severity: str = "warn", extra: dict = None) -> dict:
    """追加一条告警记录"""
    data = _load_alerts()
    alert = {
        "id": f"alert-{int(time.time())}-{service_name[:20]}",
        "service": service_name,
        "type": alert_type,
        "message": message,
        "severity": severity,  # info/warn/error/critical
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "extra": extra or {},
    }
    data["alerts"].append(alert)
    data["total"] = len(data["alerts"])
    # 保留最近100条
    if len(data["alerts"]) > 100:
        data["alerts"] = data["alerts"][-100:]
        data["total"] = len(data["alerts"])
    data["escalated"] = sum(1 for a in data["alerts"] if a.get("severity") == "critical")
    _save_alerts(data)
    return alert


def telegram_notify(text: str) -> dict:
    """发送 Telegram 告警(从环境变量读 token,没配则降级为日志)
    返回 {success, method, error}
    """
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "7332222729")  # 默认主人 ID
    proxy = os.environ.get("TELEGRAM_PROXY", "")
    if not bot_token:
        log.info("[telegram] 未配 TELEGRAM_BOT_TOKEN,降级为日志告警")
        log.warning(f"[ALERT] {text}")
        return {"success": False, "method": "log_fallback", "error": "no token"}
    try:
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        proxies = {"https": proxy} if proxy else None
        r = requests.post(url, json={"chat_id": chat_id, "text": text, "parse_mode": "HTML"},
                          timeout=10, proxies=proxies)
        if r.status_code == 200:
            log.info(f"[telegram] 告警发送成功: {text[:80]}")
            return {"success": True, "method": "telegram", "error": ""}
        else:
            log.warning(f"[telegram] 发送失败 HTTP {r.status_code}: {r.text[:200]}")
            return {"success": False, "method": "telegram", "error": f"HTTP {r.status_code}"}
    except Exception as e:
        log.error(f"[telegram] 发送异常: {e}")
        return {"success": False, "method": "telegram", "error": str(e)}


# ─── 鲁班自动维修触发 ────────────────────────────────────────────────────────
def _should_repair(service_name: str) -> bool:
    """判断是否应该触发维修(节流+并发控制)"""
    if not LUBAN_AVAILABLE:
        return False
    if _luban_repair_service is None:
        return False
    # 并发控制:同一服务正在维修则跳过
    if _repair_in_progress.get(service_name):
        log.info(f"[auto-repair] {service_name} 正在维修中,跳过")
        return False
    # 节流:5分钟内已维修过则跳过
    last_ts = _repair_cooldown.get(service_name, 0)
    if (time.time() - last_ts) < REPAIR_COOLDOWN_SEC:
        remaining = int(REPAIR_COOLDOWN_SEC - (time.time() - last_ts))
        log.info(f"[auto-repair] {service_name} 冷却中(剩 {remaining}s),跳过")
        return False
    return True


def _run_luban_repair_async(service_name: str, error_info: str, log_snippet: str):
    """在后台线程跑鲁班维修(不阻塞主流程)"""
    repair_id = f"async-{int(time.time())}"
    started_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log.info(f"[auto-repair] === 异步维修启动 {repair_id} === 服务={service_name}")
    _append_alert(service_name, "repair_started",
                  f"鲁班开始维修: {service_name} (错误: {error_info[:80]})",
                  severity="info",
                  extra={"repair_id": repair_id, "started_at": started_at})
    try:
        result = _luban_repair_service(service_name, error_info, log_snippet)
        status = result.get("status", "unknown")
        # 更新冷却时间
        _repair_cooldown[service_name] = time.time()
        # 更新失败计数
        if status in ("success", "partial"):
            _repair_failures[service_name] = 0
            _append_alert(service_name, "repair_success",
                          f"鲁班维修成功: {service_name} (状态: {status}, 耗时: {result.get('duration_sec', 0)}s)",
                          severity="info",
                          extra={"repair_id": result.get("id"), "root_cause": result.get("root_cause", "")[:200]})
            log.info(f"[auto-repair] === 维修成功 {repair_id} === {service_name}")
        else:
            _repair_failures[service_name] = _repair_failures.get(service_name, 0) + 1
            fail_count = _repair_failures[service_name]
            _append_alert(service_name, "repair_failed",
                          f"鲁班维修失败({fail_count}/{REPAIR_FAIL_THRESHOLD}): {service_name} (状态: {status})",
                          severity="warn",
                          extra={"repair_id": result.get("id"), "fail_count": fail_count})
            log.warning(f"[auto-repair] === 维修失败 {repair_id} === {service_name} 失败计数={fail_count}")
            # 3次失败升级 Telegram
            if fail_count >= REPAIR_FAIL_THRESHOLD:
                log.error(f"[auto-repair] {service_name} 连续 {fail_count} 次维修失败,升级 Telegram!")
                tg_msg = (f"🚨 <b>哨兵告警</b>\n"
                          f"服务: {service_name}\n"
                          f"错误: {error_info[:200]}\n"
                          f"鲁班维修已连续失败 {fail_count} 次\n"
                          f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                          f"请主人介入或调 103 完全体处理")
                tg_result = telegram_notify(tg_msg)
                _append_alert(service_name, "escalated_telegram",
                              f"3次失败升级Telegram: {service_name} (tg发送: {tg_result.get('method')})",
                              severity="critical",
                              extra={"tg_result": tg_result, "fail_count": fail_count})
    except Exception as e:
        log.error(f"[auto-repair] 维修异常: {e}")
        _repair_failures[service_name] = _repair_failures.get(service_name, 0) + 1
        _append_alert(service_name, "repair_exception",
                      f"鲁班维修异常: {service_name} ({str(e)[:200]})",
                      severity="error")
    finally:
        _repair_in_progress[service_name] = False


def trigger_auto_repair(service_name: str, error_info: str = "", log_snippet: str = "") -> dict:
    """触发自动维修(异步,立即返回)。
    主入口供 get_services_data() 和 /api/repair/trigger 调用。
    """
    if not _should_repair(service_name):
        return {
            "triggered": False,
            "reason": "cooldown_or_in_progress_or_unavailable",
            "service": service_name,
        }
    # 标记正在维修
    _repair_in_progress[service_name] = True
    # 启动后台线程
    t = threading.Thread(
        target=_run_luban_repair_async,
        args=(service_name, error_info, log_snippet),
        daemon=True,
        name=f"luban-repair-{service_name[:20]}"
    )
    t.start()
    log.info(f"[auto-repair] 已启动后台维修线程: {service_name}")
    return {
        "triggered": True,
        "reason": "started",
        "service": service_name,
        "started_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


# ─── 数据源 1: 项目代码监控 ──────────────────────────────────────────────────
def get_projects_data() -> dict:
    """读取项目清单 + 最新状态报告 + 合并OBS元信息(中文名/用途/层级/保留建议)"""
    data = {
        "total": 0,
        "active": 0,
        "maintaining": 0,
        "dormant": 0,
        "codegraph_indexed": 0,
        "by_language": {},
        "projects": [],
        "latest_report": None,
        "report_path": None,
        "metadata_count": 0,
        "keep_count": 0,
        "review_count": 0,
        "retire_count": 0,
        "core_count": 0,
        "non_core_count": 0,
    }

    # 加载OBS项目元信息
    proj_meta = load_project_metadata()
    data["metadata_count"] = len(proj_meta)

    # 1. 读取 project_inventory.json (新格式: dict含generated_at/total_count/projects)
    inventory = safe_read_json(PROJECT_INVENTORY, default={})
    proj_list = []
    if isinstance(inventory, dict):
        proj_list = inventory.get("projects", [])
        data["generated_at"] = inventory.get("generated_at")
    elif isinstance(inventory, list):
        proj_list = inventory
    if proj_list:
        data["projects"] = proj_list
        data["total"] = len(proj_list)
        for p in proj_list:
            active = p.get("active", "unknown")
            if active == "active":
                data["active"] += 1
            elif active == "maintaining":
                data["maintaining"] += 1
            elif active == "dormant":
                data["dormant"] += 1
            if p.get("codegraph_indexed"):
                data["codegraph_indexed"] += 1
            lang = p.get("language", "unknown")
            data["by_language"][lang] = data["by_language"].get(lang, 0) + 1

            # 合并OBS元信息(中文名/用途/层级/保留建议)
            path = p.get("path", "")
            meta = proj_meta.get(path, {})
            if meta:
                p["name_cn"] = meta.get("name_cn", "")
                p["purpose"] = meta.get("purpose", "")
                p["tier"] = meta.get("tier", "non_core")
                p["retention"] = meta.get("retention", "review")
                p["has_metadata"] = True
                # 统计保留建议
                ret = p["retention"]
                if ret == "keep":
                    data["keep_count"] += 1
                elif ret == "review":
                    data["review_count"] += 1
                elif ret == "retire":
                    data["retire_count"] += 1
                # 统计层级
                if p["tier"] == "core":
                    data["core_count"] += 1
                else:
                    data["non_core_count"] += 1
            else:
                p["has_metadata"] = False
                p["tier"] = "non_core"
                p["retention"] = "review"

    # 2. 读取最新 project-status 报告
    try:
        reports = sorted(PROJECT_STATUS_DIR.glob("project-status-*.md"), reverse=True)
        if reports:
            latest = reports[0]
            data["report_path"] = str(latest)
            data["latest_report"] = latest.name
            with open(latest, "r", encoding="utf-8") as f:
                data["report_preview"] = f.read()[:8000]
    except Exception as e:
        log.warning(f"读取项目状态报告失败: {e}")

    return data


# ─── 数据源 2: 服务运行监控(代理 9120) ───────────────────────────────────────
def get_services_data() -> dict:
    """代理 9120 旧哨兵的 /api/status,加服务分级 + 合并OBS元信息(中文名/用途/位置/保留建议)"""
    data = {
        "overall": "unknown",
        "total": 0,
        "ok": 0,
        "warn": 0,
        "error": 0,
        "core_services": [],
        "non_core_services": [],
        "source": SENTINEL_V1_URL,
    }
    # 加载OBS元信息(中文名/用途/位置/层级/保留建议)
    svc_meta = load_service_metadata()
    data["metadata_count"] = len(svc_meta)
    try:
        r = requests.get(f"{SENTINEL_V1_URL}/api/status", timeout=5)
        if r.status_code == 200:
            v1 = r.json()
            data["overall"] = v1.get("overall", "unknown")
            monitors = v1.get("monitors", [])
            data["total"] = len(monitors)
            core_names = set(CONFIG["service_tier"]["core"])
            non_core_names = set(CONFIG["service_tier"]["non_core"])
            for m in monitors:
                name = m.get("name", "")
                status = m.get("status", "unknown")
                if status == "ok":
                    data["ok"] += 1
                elif status == "warn":
                    data["warn"] += 1
                elif status == "error":
                    data["error"] += 1
                    # 自动触发鲁班维修(异步,有节流,失败3次升级Telegram)
                    try:
                        last_error = m.get("last_error", "") or m.get("meaning", "")
                        trigger_result = trigger_auto_repair(name, last_error, "")
                        m["auto_repair"] = trigger_result
                    except Exception as _e:
                        log.warning(f"触发自动维修失败 {name}: {_e}")
                # 服务分级(优先用OBS元信息,配置兜底)
                meta = svc_meta.get(name, {})
                if meta:
                    m["tier"] = meta.get("tier", "core" if name in core_names else "uncategorized")
                    m["name_cn"] = meta.get("name_cn", "")
                    m["purpose"] = meta.get("purpose", "")
                    m["location_desc"] = meta.get("location", "")
                    m["tier_reason"] = meta.get("tier_reason", "")
                    m["retention"] = meta.get("retention", "review")
                    m["retention_reason"] = meta.get("retention_reason", "")
                    m["has_metadata"] = True
                else:
                    m["tier"] = "core" if name in core_names else ("non_core" if name in non_core_names else "uncategorized")
                    m["has_metadata"] = False
                if m["tier"] == "core":
                    data["core_services"].append(m)
                else:
                    data["non_core_services"].append(m)
        else:
            data["error_msg"] = f"9120 返回 HTTP {r.status_code}"
    except Exception as e:
        data["error_msg"] = f"连接 9120 失败: {e}"
        log.warning(f"代理 9120 失败: {e}")
    return data


# ─── 数据源 3: Coding Agent 监控 ────────────────────────────────────────────
def get_agents_data() -> dict:
    """读取 agent_function_test 的 state + log"""
    data = {
        "agents": [],
        "total": 0,
        "ok": 0,
        "stale": 0,
        "latest_run": None,
    }
    state_path = SENTINEL_V2_DIR / "agent_test_state.json"
    log_path = SENTINEL_V2_DIR / "agent_test.log"
    state = safe_read_json(state_path, default={})

    now = time.time()
    threshold_stale = 30 * 60 * 2  # 60 分钟没测就算 stale
    agent_meta = {
        "hermes_gateway": {"name": "Hermes Gateway", "target": "http://192.168.0.101:8642/health", "critical": True},
        "hermes_web": {"name": "Hermes Web UI (101)", "target": "http://192.168.0.101:9119/", "critical": True},
        "claude_code": {"name": "Claude Code (鲁班)", "target": "claude --version", "critical": True},
        "openclaw": {"name": "OpenClaw (小龙虾)", "target": "workspace/SOUL.md", "critical": False},
    }
    agents = []
    for key, meta in agent_meta.items():
        ts = state.get(key)
        item = {
            "key": key,
            "name": meta["name"],
            "target": meta["target"],
            "critical": meta["critical"],
            "last_test_ts": ts,
            "last_test_str": datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S") if ts else None,
            "age_minutes": round((now - ts) / 60, 1) if ts else None,
            "status": "unknown",
        }
        if ts is None:
            item["status"] = "never_tested"
            data["stale"] += 1
        elif now - ts > threshold_stale:
            item["status"] = "stale"
            data["stale"] += 1
        else:
            item["status"] = "ok"
            data["ok"] += 1
        agents.append(item)
    all_ts = [ts for ts in state.values() if ts]
    if all_ts:
        latest = max(all_ts)
        data["latest_run"] = datetime.fromtimestamp(latest).strftime("%Y-%m-%d %H:%M:%S")
    data["agents"] = agents
    data["total"] = len(agents)

    try:
        if log_path.exists():
            with open(log_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            data["log_tail"] = "".join(lines[-20:])
    except Exception:
        pass
    return data


# ─── 数据源 4: 经验胶囊监控(SSH 103 读 /home/simon/.hermes\memories\) ──────────────────
# 缓存 60 秒,避免每次 dashboard 调用都 SSH 103 拖慢响应
_MEMORY_CACHE = {"ts": 0, "data": None}
_MEMORY_CACHE_TTL = 60  # 秒

# 校验状态缓存(避免每次刷新都跑一遍 validate_capsule.py)
_MEMORY_VALIDATE_CACHE = {"ts": 0, "data": None}
_MEMORY_VALIDATE_CACHE_TTL = 300  # 校验慢,缓存 5 分钟


def scan_memory_capsules_via_ssh() -> Optional[dict]:
    """通过 SSH 扫描 103 上的记忆库 (带 60 秒缓存)"""
    now_ts = time.time()
    if _MEMORY_CACHE["data"] is not None and now_ts - _MEMORY_CACHE["ts"] < _MEMORY_CACHE_TTL:
        return _MEMORY_CACHE["data"]

    # 列出 memories 目录所有 .md 文件 (5秒超时,避免拖慢 dashboard)
    cmd = 'powershell -Command "Get-ChildItem -Path I:\\.hermes\\memories\\*.md | Select-Object Name,Length,LastWriteTime | ConvertTo-Json -Compress"'
    rc, out, err = ssh_103_run(cmd, timeout=8)
    if rc != 0 or not out.strip():
        return None
    try:
        files = json.loads(out)
        if isinstance(files, dict):
            files = [files]
    except json.JSONDecodeError:
        return None

    prefix_map = CONFIG["memory_capsules"]["agent_prefixes"]
    result = {
        "total_files": len(files),
        "by_prefix": {},
        "files": [],
        "index_md": None,
        "memory_md": None,
        "user_md": None,
    }
    for f in files:
        name = f.get("Name", "")
        size = f.get("Length", 0)
        try:
            mtime_str = f.get("LastWriteTime", "")
            if mtime_str.startswith("/Date("):
                ts = int(mtime_str.split("(")[1].split(")")[0].split("+")[0]) / 1000
                mtime = datetime.fromtimestamp(ts)
            else:
                mtime = datetime.fromisoformat(mtime_str.replace("Z", "+00:00"))
        except Exception:
            mtime = None
        # 分类
        prefix = "other"
        for p in prefix_map:
            if name.startswith(p + "-") or name.startswith(p + "_"):
                prefix = p
                break
        if name == "INDEX.md":
            prefix = "index"
        elif name == "MEMORY.md":
            prefix = "memory"
        elif name == "USER.md":
            prefix = "user"
        over_limit = size > CONFIG["memory_capsules"]["capsule_max_bytes"]
        item = {
            "name": name,
            "size": size,
            "mtime": mtime.strftime("%Y-%m-%d %H:%M:%S") if mtime else None,
            "prefix": prefix,
            "agent_name": prefix_map.get(prefix, prefix),
            "over_limit": over_limit,
        }
        result["files"].append(item)
        result["by_prefix"][prefix] = result["by_prefix"].get(prefix, 0) + 1
        if prefix == "index":
            result["index_md"] = item
        elif prefix == "memory":
            result["memory_md"] = item
        elif prefix == "user":
            result["user_md"] = item

    # 读取 INDEX.md 行数 (5秒超时)
    if result["index_md"]:
        rc2, out2, _ = ssh_103_run('powershell -Command "(Get-Content I:\\.hermes\\memories\\INDEX.md | Measure-Object -Line).Lines"', timeout=5)
        if rc2 == 0 and out2.strip():
            try:
                result["index_lines"] = int(out2.strip())
                result["index_over_limit"] = result["index_lines"] > CONFIG["memory_capsules"]["index_max_lines"]
            except ValueError:
                pass

    # 读取最新衰减报告 (5秒超时,只取文件名不读内容,避免拖慢)
    cmd3 = 'powershell -Command "Get-ChildItem -Path I:\\.hermes\\memories\\decay-report-*.md | Sort-Object LastWriteTime -Descending | Select-Object -First 1 -ExpandProperty Name"'
    rc3, out3, _ = ssh_103_run(cmd3, timeout=5)
    if rc3 == 0 and out3.strip():
        result["latest_decay_report"] = out3.strip()

    # 写入缓存
    _MEMORY_CACHE["data"] = result
    _MEMORY_CACHE["ts"] = now_ts
    return result


def get_memory_data() -> dict:
    """获取经验胶囊监控数据(SSH 到 103)"""
    data = {
        "source": "unknown",
        "available": False,
        "scan": None,
    }
    remote = scan_memory_capsules_via_ssh()
    if remote:
        data["source"] = "ssh_103"
        data["available"] = True
        data["scan"] = remote
        return data
    data["error_msg"] = "无法访问记忆库(SSH 103 失败)"
    return data


def validate_memory_capsules_via_ssh() -> Optional[dict]:
    """通过 SSH 跑 validate_all.py 批量校验所有胶囊(带 5 分钟缓存)

    返回格式:
        {
            "summary": {"total": N, "pass": N, "fail": N, "non_capsule": N, "error": N},
            "files": [{name, status, capsule_count, errors, warnings}, ...],
            "validated_at": "YYYY-MM-DD HH:MM:SS"
        }
    """
    now_ts = time.time()
    if _MEMORY_VALIDATE_CACHE["data"] is not None and now_ts - _MEMORY_VALIDATE_CACHE["ts"] < _MEMORY_VALIDATE_CACHE_TTL:
        cached = _MEMORY_VALIDATE_CACHE["data"]
        cached["cached"] = True
        return cached

    # SSH 跑 validate_all.py,30 秒超时(58 个文件每个 0.5s 约 30s)
    cmd = 'python I:\\.hermes\\scripts\\memory\\validate_all.py'
    rc, out, err = ssh_103_run(cmd, timeout=45)
    if rc != 0 or not out.strip():
        return {"error": f"SSH 执行失败: rc={rc} err={err[:200]}", "summary": None, "files": []}
    try:
        data = json.loads(out)
        data["validated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        data["cached"] = False
        # 写缓存
        _MEMORY_VALIDATE_CACHE["data"] = data
        _MEMORY_VALIDATE_CACHE["ts"] = now_ts
        return data
    except json.JSONDecodeError as e:
        return {"error": f"JSON 解析失败: {e}", "raw_out": out[:500]}


# ─── 数据源 5: Hermes 深度监控(日志分析+故障模式+路由统计) ────────────────────
_HERMES_DEEP_CACHE = {"ts": 0, "data": None}
_HERMES_DEEP_CACHE_TTL = 300  # 5 分钟缓存


def get_hermes_deep() -> dict:
    """在 101 本地跑 analyze_hermes_logs.py 分析 Hermes 日志

    返回:
        - top_failures: Top5 故障模式 (HTTP 4xx/5xx, RuntimeError)
        - routing: 路由统计 (Top路由路径 + 原因分布)
        - recent_errors: 最近10条错误
    """
    now_ts = time.time()
    if _HERMES_DEEP_CACHE["data"] is not None and now_ts - _HERMES_DEEP_CACHE["ts"] < _HERMES_DEEP_CACHE_TTL:
        return _HERMES_DEEP_CACHE["data"]

    script = SENTINEL_V2_DIR / "analyze_hermes_logs.py"
    rc, out, err = safe_run(["python3", str(script)], timeout=30)
    if rc != 0 or not out.strip():
        return {"error": f"analyze_hermes_logs.py 失败: rc={rc} err={err[:200]}"}
    try:
        data = json.loads(out)
        data["cached"] = False
        _HERMES_DEEP_CACHE["data"] = data
        _HERMES_DEEP_CACHE["ts"] = now_ts
        return data
    except json.JSONDecodeError as e:
        return {"error": f"JSON 解析失败: {e}", "raw_out": out[:300]}


# ─── 数据源 6: CodeGraph 索引状态(SSH 103 批量查所有项目) ────────────────────
_CODEGRAPH_CACHE = {"ts": 0, "data": None}
_CODEGRAPH_CACHE_TTL = 300  # 5 分钟缓存


def get_codegraph_status() -> dict:
    """通过 SSH 跑 batch_codegraph_status.py 批量查所有项目 CodeGraph 索引状态

    返回: {total, indexed, results: [{path, initialized, lastIndexed, error}]}
    """
    now_ts = time.time()
    if _CODEGRAPH_CACHE["data"] is not None and now_ts - _CODEGRAPH_CACHE["ts"] < _CODEGRAPH_CACHE_TTL:
        return _CODEGRAPH_CACHE["data"]

    # 82 个项目每个 8s 超时,总计给 5 分钟
    cmd = 'python I:\\.hermes\\scripts\\memory\\batch_codegraph_status.py'
    rc, out, err = ssh_103_run(cmd, timeout=300)
    if rc != 0 or not out.strip():
        return {"error": f"SSH 执行失败: rc={rc} err={err[:200]}"}
    try:
        data = json.loads(out)
        data["cached"] = False
        _CODEGRAPH_CACHE["data"] = data
        _CODEGRAPH_CACHE["ts"] = now_ts
        return data
    except json.JSONDecodeError as e:
        return {"error": f"JSON 解析失败: {e}", "raw_out": out[:300]}


# ─── CodeGraph 查询 ────────────────────────────────────────────────────────
def query_codegraph(project_path: str, query: str, kind: str = None, limit: int = 10) -> dict:
    """调用 codegraph 命令查询项目代码索引"""
    cg_dir = Path(project_path) / ".codegraph"
    if not cg_dir.exists():
        return {"available": False, "error": "项目未建 codegraph 索引"}
    cmd = ["codegraph", "query", query, "--json"]
    if kind:
        cmd += ["--kind", kind]
    if limit:
        cmd += ["--limit", str(limit)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=15,
                          cwd=project_path, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            return {"available": True, "error": r.stderr[:500] or f"exit {r.returncode}"}
        try:
            return {"available": True, "results": json.loads(r.stdout)}
        except json.JSONDecodeError:
            return {"available": True, "output": r.stdout[:2000]}
    except subprocess.TimeoutExpired:
        return {"available": True, "error": "Timeout"}
    except Exception as e:
        return {"available": True, "error": str(e)}


# ─── Flask 应用 ────────────────────────────────────────────────────────────
app = Flask(__name__, static_folder=str(STATIC_DIR))
CORS(app)


@app.route("/")
def index():
    """主页面"""
    index_html = STATIC_DIR / "index.html"
    if index_html.exists():
        return index_html.read_text(encoding="utf-8")
    return "<h1>Sentinel Hub v2</h1><p>static/index.html 不存在</p>"


@app.route("/api/dashboard")
def dashboard():
    """总览:4 个标签页的汇总状态 + 健康分计算 (并行调用,独立超时)"""
    # 并行调用 5 个数据源,每个有独立超时,避免单项卡死拖累全部
    results = {"projects": None, "services": None, "agents": None, "memory": None, "hermes_deep": None}
    errors = {}
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {
            pool.submit(get_projects_data): "projects",
            pool.submit(get_services_data): "services",
            pool.submit(get_agents_data): "agents",
            pool.submit(get_memory_data): "memory",
            pool.submit(get_hermes_deep): "hermes_deep",
        }
        for fut in as_completed(futures, timeout=20):
            key = futures[fut]
            try:
                results[key] = fut.result(timeout=1)
            except (Exception, FuturesTimeoutError) as e:
                errors[key] = str(e)[:100]
    # 超时的数据源用空 dict 兜底
    projects = results["projects"] or {"total": 0, "active": 0, "codegraph_indexed": 0, "latest_report": None}
    services = results["services"] or {"total": 0, "ok": 0, "warn": 0, "error": 0, "overall": "unknown"}
    agents = results["agents"] or {"total": 0, "ok": 0, "stale": 0, "latest_run": None}
    memory = results["memory"] or {"available": False, "source": "unknown", "scan": {}}
    hermes_deep = results["hermes_deep"] or {"error": "timeout"}

    # 健康分计算 (每项有扣分上限,避免单项过多导致总分归零)
    score = 100
    deductions = []
    if services.get("error", 0) > 0:
        d = min(services["error"] * 5, 30)  # 上限30分
        score -= d
        deductions.append(f"服务 error {services['error']} 项 (-{d}, 上限30)")
    if services.get("warn", 0) > 0:
        d = min(services["warn"] * 2, 10)  # 上限10分
        score -= d
        deductions.append(f"服务 warn {services['warn']} 项 (-{d}, 上限10)")
    if agents.get("stale", 0) > 0:
        d = min(agents["stale"] * 8, 24)  # 上限24分
        score -= d
        deductions.append(f"Agent stale {agents['stale']} 个 (-{d}, 上限24)")
    if not memory.get("available"):
        score -= 10
        deductions.append("记忆库访问失败 (-10)")
    scan = memory.get("scan") or {}
    over_limit_files = [f for f in scan.get("files", []) if f.get("over_limit")]
    if over_limit_files:
        d = min(len(over_limit_files) * 1, 15)  # 每条1分,上限15分
        score -= d
        deductions.append(f"胶囊超 800 字节 {len(over_limit_files)} 条 (-{d}, 每条1分上限15)")
    if scan.get("index_over_limit"):
        score -= 5
        deductions.append("INDEX.md 超 50 行 (-5)")
    # Hermes 深度监控的故障模式扣分(按 top_failures 总次数)
    if hermes_deep and not hermes_deep.get("error"):
        top_failures = hermes_deep.get("failures", {}).get("top_failures", [])
        total_failures = sum(f.get("count", 0) for f in top_failures)
        if total_failures > 0:
            # 每10次故障扣1分,上限15分
            d = min(total_failures // 10, 15)
            if d > 0:
                score -= d
                top_pat = top_failures[0].get("pattern", "未知") if top_failures else "未知"
                deductions.append(f"Hermes 日志故障 {total_failures} 次 (Top: {top_pat[:30]}) (-{d}, 上限15)")
    score = max(0, score)

    return jsonify({
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "overall_score": score,
        "deductions": deductions,
        "summary": {
            "projects": {
                "total": projects["total"],
                "active": projects["active"],
                "codegraph_indexed": projects["codegraph_indexed"],
                "latest_report": projects.get("latest_report"),
            },
            "services": {
                "total": services["total"],
                "ok": services["ok"],
                "warn": services["warn"],
                "error": services["error"],
                "overall": services["overall"],
            },
            "agents": {
                "total": agents["total"],
                "ok": agents["ok"],
                "stale": agents["stale"],
                "latest_run": agents.get("latest_run"),
            },
            "memory": {
                "available": memory.get("available", False),
                "source": memory.get("source"),
                "total_files": scan.get("total_files", 0),
                "by_prefix": scan.get("by_prefix", {}),
                "index_over_limit": scan.get("index_over_limit", False),
                "latest_decay_report": scan.get("latest_decay_report"),
            },
            "hermes_deep": {
                "available": not bool(hermes_deep.get("error")),
                "error": hermes_deep.get("error"),
                "top_failure": hermes_deep.get("failures", {}).get("top_failures", [{}])[0].get("pattern") if hermes_deep.get("failures", {}).get("top_failures") else None,
                "total_routes": hermes_deep.get("routing", {}).get("total_routes", 0),
                "top_route": hermes_deep.get("routing", {}).get("top_routes", [{}])[0] if hermes_deep.get("routing", {}).get("top_routes") else None,
            },
        },
    })


@app.route("/api/projects")
def projects():
    return jsonify(get_projects_data())


@app.route("/api/projects/<path:name>")
def project_detail(name: str):
    data = get_projects_data()
    for p in data["projects"]:
        if name in p.get("name", "") or name in p.get("path", ""):
            return jsonify(p)
    return jsonify({"error": "项目不存在"}), 404


@app.route("/api/services")
def services():
    return jsonify(get_services_data())


@app.route("/api/services/<path:name>")
def service_detail(name: str):
    services_data = get_services_data()
    for s in services_data["core_services"] + services_data["non_core_services"]:
        if name in s.get("name", ""):
            return jsonify(s)
    return jsonify({"error": "服务不存在"}), 404


@app.route("/api/agents")
def agents():
    return jsonify(get_agents_data())


@app.route("/api/memory")
def memory():
    return jsonify(get_memory_data())


@app.route("/api/memory/validate")
def memory_validate():
    """批量校验所有记忆胶囊,返回每个文件的 PASS/FAIL/NON_CAPSULE 状态

    用于在面板上"管理经验胶囊存录"——一眼看出哪些胶囊格式不合规。
    """
    return jsonify(validate_memory_capsules_via_ssh())


@app.route("/api/hermes/deep")
def hermes_deep():
    """Hermes 深度监控:日志分析+故障模式+路由统计

    返回:
        - top_failures: Top5 故障模式 (HTTP 4xx/5xx, RuntimeError, 关联任务)
        - routing: 路由统计 (总路由次数 + Top路由路径 + 原因分布)
        - recent_errors: 最近10条错误日志
        - log_files: 日志文件大小
    """
    return jsonify(get_hermes_deep())


@app.route("/api/projects/codegraph")
def projects_codegraph():
    """批量查询所有项目 CodeGraph 索引状态

    返回每个项目的:initialized/lastIndexed/version/error
    用于让哨兵"根据索引内容监控代码"——一眼看出哪些项目还没建索引。
    """
    return jsonify(get_codegraph_status())


@app.route("/api/codegraph")
def codegraph_query():
    project_path = request.args.get("project_path", "")
    query = request.args.get("query", "")
    kind = request.args.get("kind")
    try:
        limit = int(request.args.get("limit", "10"))
    except ValueError:
        limit = 10
    return jsonify(query_codegraph(project_path, query, kind, limit))


@app.route("/api/config")
def get_config():
    return jsonify({
        "port": CONFIG["port"],
        "host": CONFIG["host"],
        "service_tier": CONFIG["service_tier"],
        "memory_capsules": CONFIG["memory_capsules"],
    })


@app.route("/api/metadata/refresh")
def metadata_refresh():
    """强制刷新OBS元信息缓存(主人修改OBS元信息后调用此接口立即生效)"""
    try:
        result = refresh_metadata_cache()
        return jsonify({"status": "ok", **result})
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500


@app.route("/api/metadata")
def metadata_overview():
    """返回元信息总览(服务/项目元信息的统计摘要)"""
    svc_meta = load_service_metadata()
    proj_meta = load_project_metadata()
    # 读取OBS元信息文件的元数据
    svc_data = safe_read_json(SERVICE_META_PATH, default={})
    proj_data = safe_read_json(PROJECT_META_PATH, default={})
    return jsonify({
        "service": {
            "total": len(svc_meta),
            "_meta": svc_data.get("_meta", {}),
            "_summary": svc_data.get("_summary", {}),
        },
        "project": {
            "total": len(proj_meta),
            "_meta": proj_data.get("_meta", {}),
            "_summary": proj_data.get("_summary", {}),
        },
        "service_meta_path": str(SERVICE_META_PATH),
        "project_meta_path": str(PROJECT_META_PATH),
    })


# ─── 维修历史/告警 路由 ──────────────────────────────────────────────────────
@app.route("/api/repair/stats")
def repair_stats():
    """鲁班维修统计(总数/成功/失败/今日/按服务聚合)"""
    if not LUBAN_AVAILABLE:
        return jsonify({"error": "luban_repair 模块未加载", "available": False})
    return jsonify(_luban_get_stats())


@app.route("/api/repair/history")
def repair_history():
    """维修历史列表(默认最近20条,可按 service 过滤)"""
    if not LUBAN_AVAILABLE:
        return jsonify({"error": "luban_repair 模块未加载", "available": False})
    limit = request.args.get("limit", "20")
    service = request.args.get("service", "")
    try:
        limit = int(limit)
    except ValueError:
        limit = 20
    return jsonify(_luban_get_history(limit=limit, service=service or None))


@app.route("/api/repair/detail/<repair_id>")
def repair_detail(repair_id):
    """查询单条维修记录的完整详情(含 luban_response 全文)"""
    if not LUBAN_AVAILABLE:
        return jsonify({"error": "luban_repair 模块未加载", "available": False})
    detail = _luban_get_detail(repair_id)
    if detail is None:
        return jsonify({"error": "未找到该维修记录", "id": repair_id}), 404
    return jsonify(detail)


@app.route("/api/repair/trigger", methods=["GET", "POST"])
def repair_trigger():
    """手动触发鲁班维修(供主人在前端点按钮触发)
    参数: service(必须), error(可选), log(可选)
    """
    if not LUBAN_AVAILABLE:
        return jsonify({"error": "luban_repair 模块未加载", "available": False})
    # GET 和 POST 都支持
    if request.method == "POST":
        params = request.get_json() or request.form
    else:
        params = request.args
    service = params.get("service", "").strip()
    error_info = params.get("error", "手动触发维修").strip()
    log_snippet = params.get("log", "").strip()
    if not service:
        return jsonify({"error": "缺少 service 参数", "usage": "?service=服务名&error=错误描述"}), 400
    result = trigger_auto_repair(service, error_info, log_snippet)
    return jsonify({
        "service": service,
        "trigger_result": result,
        "available": LUBAN_AVAILABLE,
    })


@app.route("/api/repair/failures")
def repair_failures():
    """查询最近N小时内某服务的失败维修(供主人判断是否需要介入)"""
    if not LUBAN_AVAILABLE:
        return jsonify({"error": "luban_repair 模块未加载", "available": False})
    service = request.args.get("service", "")
    try:
        hours = int(request.args.get("hours", "24"))
    except ValueError:
        hours = 24
    failures = _luban_get_recent_failures(service=service or None, hours=hours)
    return jsonify({
        "service": service or "all",
        "hours": hours,
        "failures": failures,
        "count": len(failures),
        "threshold": REPAIR_FAIL_THRESHOLD,
    })


@app.route("/api/alerts")
def alerts_list():
    """查询告警列表(最近100条,可按 severity 过滤)"""
    data = _load_alerts()
    severity = request.args.get("severity", "")
    alerts = data.get("alerts", [])
    if severity:
        alerts = [a for a in alerts if a.get("severity") == severity]
    # 倒序(最新在前)
    alerts_sorted = sorted(alerts, key=lambda a: a.get("timestamp", ""), reverse=True)
    return jsonify({
        "total": data.get("total", 0),
        "escalated": data.get("escalated", 0),
        "returned": len(alerts_sorted),
        "alerts": alerts_sorted,
        "luban_available": LUBAN_AVAILABLE,
        "repair_failures": dict(_repair_failures),
        "repair_in_progress": dict(_repair_in_progress),
    })


@app.route("/api/alerts/clear", methods=["GET", "POST"])
def alerts_clear():
    """清空告警列表(供主人手动清理)"""
    ok = _save_alerts({"alerts": [], "total": 0, "escalated": 0})
    return jsonify({"status": "ok" if ok else "error", "cleared_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})


@app.route("/health")
def health():
    return jsonify({"status": "ok", "version": "2.0.0", "timestamp": time.time(), "luban_available": LUBAN_AVAILABLE})


if __name__ == "__main__":
    log.info("=" * 60)
    log.info("Sentinel Hub v2 启动中 (Flask + waitress 生产级 WSGI)")
    log.info(f"端口: {CONFIG['port']}, 配置: {CONFIG_PATH}")
    log.info("=" * 60)
    # 优先用 waitress(生产级 WSGI,无 dev server 卡死 bug)
    # 回退到 Flask dev server(如果 waitress 未装)
    try:
        import waitress
        log.info("使用 waitress 作为 WSGI 服务器")
        waitress.serve(
            app,
            host=CONFIG["host"],
            port=CONFIG["port"],
            threads=8,
            connection_limit=100,
            channel_timeout=30,
        )
    except ImportError:
        log.warning("waitress 未安装,回退到 Flask dev server")
        app.run(host=CONFIG["host"], port=CONFIG["port"], debug=False, threaded=True)
