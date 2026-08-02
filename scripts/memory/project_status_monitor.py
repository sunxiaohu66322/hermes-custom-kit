#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""project_status_monitor.py — 项目状态监控看板

每天早上7点由 hermes cron 调用，扫描所有进行中的项目状态，生成markdown报告。

监控维度：
1. 代码最近修改时间（本地os.path 或 远程SSH stat）
2. 服务是否在跑（有端口的探活端口）
3. 测试是否通过（有tests目录的跑一下测试）
4. 归档状态（Obsidian里有没有归档文件）

健康分计算：
- 代码1周内修改过 +1分，1个月 +0.5分，超1月 0分
- 服务在跑 +1分，没跑 0分（无端口的 N/A）
- 测试通过 +1分，没测试 N/A
- 已归档 +1分，没归档 0分
- 总分4分=健康，2-3分=注意，0-1分=停摆

报告输出：/home/simon/.hermes/memories/project-status-YYYY-MM-DD.md

挂到hermes cron:
  hermes cron create --name project-status-monitor \
    --script memory/project_status_monitor.py --no-agent '0 7 * * *'

退出码: 0=成功, 1=致命错误
"""
from __future__ import annotations

import os
import re
import shlex
import socket
import subprocess
import sys
from datetime import datetime, date, timedelta
from pathlib import Path

# ============================================================
# 配置区
# ============================================================

# 101节点（本机）的SSH目标，用于查远程项目
HOST_103 = "192.168.0.103"
SSH_USER_103 = "Administrator"  # 103是Windows，用户名是Administrator
SSH_KEY = "/home/simon/.ssh/id_ed25519"  # 101→103免密用ed25519私钥
SSH_OPTS = f"-i {SSH_KEY} -o ConnectTimeout=5 -o StrictHostKeyChecking=no -o BatchMode=yes"

# Obsidian 归档目录（在103节点上）
OBSIDIAN_ARCHIVE_DIR = r"G:\Users\Administrator\Documents\BaiduSyncdisk\obsidian\10-AI互动库\02-项目档案\自建资产"

# 报告输出目录
REPORT_DIR = Path.home() / ".hermes" / "memories"

# 监控项目清单
PROJECTS = [
    {
        "name": "mindflow思维导图生成器",
        "path": "D:/SimonApp/apps/mindflow",
        "host": "103",
        "port": None,
        "tests": True,
        "test_cmd": "cd /d D:\\SimonApp\\apps\\mindflow && python tests\\test_core.py",
        "archive_keyword": "MindFlow",
    },
    {
        "name": "react-flow-demo架构图",
        "path": "I:/react-flow-demo",
        "host": "103",
        "port": 9125,
        "tests": False,
        "archive_keyword": "ReactFlow",
    },
    {
        "name": "任务线整理系统-后台核心",
        "path": "/home/simon/.hermes/memory-steward",
        "host": "101",
        "port": 8791,
        "tests": False,
        "archive_keyword": "任务线整理系统-后台核心",
    },
    {
        "name": "思源笔记",
        "path": "docker:siyuan",
        "host": "101",
        "port": 6806,
        "tests": False,
        "archive_keyword": "思源笔记",
    },
    {
        "name": "记忆系统-衰减巡检",
        "path": "/home/simon/.hermes/scripts/memory",
        "host": "103",
        "port": None,
        "tests": False,
        "archive_keyword": "记忆系统优化",
    },
    {
        "name": "错误闭环插件-101",
        "path": "/home/simon/.hermes/plugins/error-deep-memory",
        "host": "101",
        "port": None,
        "tests": False,
        "archive_keyword": "记忆系统优化",
    },
    {
        "name": "错误闭环插件-103",
        "path": "/home/simon/.hermes/plugins/error-deep-memory",
        "host": "103",
        "port": None,
        "tests": False,
        "archive_keyword": "记忆系统优化",
    },
    # ========== 2026-06-29 扩展: 活跃项目全覆盖 ==========
    {
        "name": "SimonApp核心-core",
        "path": "D:/SimonApp/core",
        "host": "103",
        "port": None,
        "tests": False,
        "archive_keyword": "SimonApp",
    },
    {
        "name": "SimonApp桌面端-desktop",
        "path": "D:/SimonApp/desktop",
        "host": "103",
        "port": None,
        "tests": False,
        "archive_keyword": "SimonApp",
    },
    {
        "name": "SimonApp桥接器-everything-bridge",
        "path": "D:/SimonApp/everything-bridge",
        "host": "103",
        "port": None,
        "tests": False,
        "archive_keyword": "SimonApp",
    },
    {
        "name": "Skills管理器-skill-hub-manager",
        "path": "I:/skill-hub-manager",
        "host": "103",
        "port": 8096,
        "tests": False,
        "archive_keyword": "Skills管理器",
    },
    {
        "name": "SimonApp工具集-tools",
        "path": "D:/SimonApp/tools",
        "host": "103",
        "port": None,
        "tests": False,
        "archive_keyword": "SimonApp",
    },
    {
        "name": "Trae规则配置-trae",
        "path": "I:/trae",
        "host": "103",
        "port": None,
        "tests": False,
        "archive_keyword": "Trae",
    },
    {
        "name": "SimonApp2",
        "path": "I:/simonapp2",
        "host": "103",
        "port": None,
        "tests": False,
        "archive_keyword": "SimonApp",
    },
    {
        "name": "AI思维导图-ai-mindmap",
        "path": "D:/SimonApp/apps/ai-mindmap",
        "host": "103",
        "port": None,
        "tests": False,
        "archive_keyword": "MindFlow",
    },
    {
        "name": "Codex配置-codex_anthropic_home",
        "path": "I:/codex_anthropic_home",
        "host": "103",
        "port": None,
        "tests": False,
        "archive_keyword": "Codex",
    },
    {
        "name": "SimonApp脚本-Scripts",
        "path": "D:/SimonApp/Scripts",
        "host": "103",
        "port": None,
        "tests": False,
        "archive_keyword": "SimonApp",
    },
    {
        "name": "I盘工具集-tools",
        "path": "I:/tools",
        "host": "103",
        "port": None,
        "tests": False,
        "archive_keyword": "Tools",
    },
]


# ============================================================
# 工具函数
# ============================================================

def run_cmd(cmd: str, timeout: int = 15) -> tuple:
    """跑shell命令，返回 (returncode, stdout, stderr)。
    超时返回 (-1, "", "timeout")。
    """
    try:
        r = subprocess.run(
            cmd, shell=True, capture_output=True, text=True, timeout=timeout
        )
        return r.returncode, r.stdout.strip(), r.stderr.strip()
    except subprocess.TimeoutExpired:
        return -1, "", "timeout"
    except Exception as e:
        return -2, "", str(e)


def ssh_run_103(cmd: str, timeout: int = 15) -> tuple:
    """SSH到103执行命令，返回 (returncode, stdout, stderr)。
    BatchMode=yes 避免密码交互卡住。
    用shlex.quote正确转义命令，避免引号冲突（PowerShell命令里有双引号时不会断）。
    """
    ssh_cmd = f"ssh {SSH_OPTS} {SSH_USER_103}@{HOST_103} {shlex.quote(cmd)}"
    return run_cmd(ssh_cmd, timeout=timeout)


def probe_port(host: str, port: int, timeout: float = 3.0) -> bool:
    """探活端口，返回 True=在跑 / False=没跑。"""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except (socket.timeout, ConnectionRefusedError, OSError):
        return False


def parse_mtime_101(path: str):
    """101本地路径的mtime，返回 datetime 或 None。"""
    try:
        p = Path(path)
        if not p.exists():
            return None
        # 如果是目录，取目录下最新修改的文件
        if p.is_dir():
            latest = max(
                (f.stat().st_mtime for f in p.rglob("*") if f.is_file()),
                default=p.stat().st_mtime,
            )
        else:
            latest = p.stat().st_mtime
        return datetime.fromtimestamp(latest)
    except Exception:
        return None


def parse_mtime_103(path: str):
    """103远程Windows路径的mtime，通过SSH+PowerShell查。
    返回 datetime 或 None。

    注意：用 (Get-Item).LastWriteTime 查目录本身mtime，不用 -Recurse（递归太慢会超时）。
    目录mtime在git pull/修改代码时会更新，足够监控用。
    """
    # 路径转换：D:/xxx → D:\xxx
    win_path = path.replace("/", "\\")
    # 用 ToString('o') 输出ISO格式，方便解析
    ps_cmd = (
        f'powershell -Command "(Get-Item \'{win_path}\').LastWriteTime.ToString(\'o\')"'
    )
    rc, out, err = ssh_run_103(ps_cmd, timeout=15)
    if rc != 0 or not out:
        # 退而求其次：不带格式化输出
        ps_cmd2 = f'powershell -Command "(Get-Item \'{win_path}\').LastWriteTime.ToString()"'
        rc2, out2, err2 = ssh_run_103(ps_cmd2, timeout=15)
        if rc2 != 0 or not out2:
            return None
        out = out2
    # PowerShell 输出格式可能是 "2026-06-29T14:30:00.0000000+08:00" 或 "06/29/2026 14:30:00"
    for fmt in (
        "%Y-%m-%dT%H:%M:%S.%f%z",
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%d %H:%M:%S",
        "%m/%d/%Y %H:%M:%S",
    ):
        try:
            # 截掉时区里的冒号（Python的%z在3.7+支持+08:00）
            s = out.strip()
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    # 兜底：用正则提取
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2}):(\d{2})", out)
    if m:
        try:
            return datetime(
                int(m[1]), int(m[2]), int(m[3]), int(m[4]), int(m[5]), int(m[6])
            )
        except ValueError:
            pass
    return None


def get_mtime(project: dict):
    """根据host选择本地或远程查mtime。"""
    path = project["path"]
    host = project["host"]
    if host == "101":
        # 思源笔记是docker容器，路径特殊处理
        if path.startswith("docker:"):
            # docker容器的"修改时间"用 docker inspect 查
            container = path.split(":", 1)[1]
            rc, out, _ = run_cmd(
                f"docker inspect --format '{{{{.State.StartedAt}}}}' {container} 2>/dev/null"
            )
            if rc == 0 and out:
                try:
                    return datetime.fromisoformat(out.replace("Z", "+00:00"))
                except Exception:
                    pass
            return None
        return parse_mtime_101(path)
    elif host == "103":
        return parse_mtime_103(path)
    return None


def check_service(project: dict):
    """探活端口，返回 (status, detail)。
    status: 'running' / 'down' / 'n/a'
    detail: 字符串说明
    """
    port = project.get("port")
    if not port:
        return "n/a", "无端口"
    host = project["host"]
    target = "127.0.0.1" if host == "101" else HOST_103
    ok = probe_port(target, port)
    if ok:
        return "running", f"端口{port}在跑"
    else:
        return "down", f"端口{port}没跑"


def check_tests(project: dict):
    """跑测试，返回 (status, detail)。
    status: 'pass' / 'fail' / 'n/a' / 'unreachable'
    """
    if not project.get("tests"):
        return "n/a", "无测试"
    test_cmd = project.get("test_cmd")
    if not test_cmd:
        return "n/a", "无测试命令"
    host = project["host"]
    if host == "101":
        rc, out, err = run_cmd(test_cmd, timeout=60)
    else:
        # 103的测试要通过SSH跑，用shlex.quote避免引号冲突
        ssh_cmd = f'ssh {SSH_OPTS} {SSH_USER_103}@{HOST_103} {shlex.quote(test_cmd)}'
        rc, out, err = run_cmd(ssh_cmd, timeout=60)
    if rc == 0:
        return "pass", "测试通过"
    elif rc == -1:
        return "fail", "测试超时"
    elif rc == 255:
        # SSH连接失败（255通常是SSH错误）
        return "unreachable", "远程不可达(SSH未配免密)"
    else:
        # 检查输出里有没有"测试结果: 通过"
        if out and "通过" in out and "失败 0" in out:
            return "pass", "测试通过"
        return "fail", f"测试失败(rc={rc})"


def check_archive(project: dict):
    """检查Obsidian里有没有归档文件，返回 (status, detail)。
    status: 'archived' / 'not_archived' / 'unreachable'
    """
    keyword = project.get("archive_keyword")
    if not keyword:
        return "unreachable", "无归档关键词"
    # Obsidian在103上，SSH到103查
    ps_cmd = (
        f'powershell -Command "Get-ChildItem -Path \'{OBSIDIAN_ARCHIVE_DIR}\' -Filter \'*.md\' '
        f'-ErrorAction SilentlyContinue | Where-Object {{$_.Name -like \'*{keyword}*\'}} | '
        f'Select-Object -ExpandProperty Name"'
    )
    rc, out, err = ssh_run_103(ps_cmd, timeout=15)
    if rc != 0:
        return "unreachable", "远程不可达(SSH未配免密)"
    if out and out.strip():
        files = [f for f in out.strip().split("\n") if f.strip()]
        if files:
            return "archived", f"已归档({len(files)}个)"
    return "not_archived", "未归档"


# ============================================================
# 健康分计算
# ============================================================

def _to_naive(dt):
    """把datetime统一成offset-naive（去掉时区），避免相减报错。"""
    if dt is None:
        return None
    if dt.tzinfo is not None:
        # 转成本地时间再去掉时区
        return dt.astimezone().replace(tzinfo=None)
    return dt


def calc_health_score(mtime, service_status, test_status, archive_status):
    """算健康分，返回 (score, max_score, level)。
    score: 0-4
    max_score: 4 (无端口/无测试时调低)
    level: '健康' / '注意' / '停摆'
    """
    score = 0
    max_score = 0

    # 统一时区（docker inspect 返回带时区的，其他不带）
    mtime = _to_naive(mtime)

    # 代码修改时间（必查项）
    max_score += 1
    if mtime:
        now = datetime.now()
        days_ago = (now - mtime).total_seconds() / 86400
        if days_ago <= 7:
            score += 1
        elif days_ago <= 30:
            score += 0.5

    # 服务状态（有端口的才算，unreachable 算 N/A）
    if service_status not in ("n/a", "unreachable"):
        max_score += 1
        if service_status == "running":
            score += 1

    # 测试状态（有测试的才算，unreachable 算 N/A）
    if test_status not in ("n/a", "unreachable"):
        max_score += 1
        if test_status == "pass":
            score += 1

    # 归档状态（必查项，unreachable 算 N/A 不计入分母）
    if archive_status != "unreachable":
        max_score += 1
        if archive_status == "archived":
            score += 1

    # 评级
    if max_score == 0:
        level = "未知"
    elif score >= max_score * 0.75:
        level = "健康"
    elif score >= max_score * 0.5:
        level = "注意"
    else:
        level = "停摆"

    return score, max_score, level


# ============================================================
# 报告生成
# ============================================================

def fmt_mtime(mtime):
    """格式化mtime为字符串。"""
    if mtime is None:
        return "未知"
    mtime = _to_naive(mtime)
    now = datetime.now()
    days_ago = (now - mtime).total_seconds() / 86400
    if days_ago < 1:
        return f"今天({mtime.strftime('%H:%M')})"
    elif days_ago < 2:
        return f"昨天({mtime.strftime('%m-%d %H:%M')})"
    elif days_ago < 7:
        return f"{int(days_ago)}天前({mtime.strftime('%m-%d')})"
    elif days_ago < 30:
        return f"{int(days_ago)}天前({mtime.strftime('%m-%d')})"
    else:
        return f"{int(days_ago)}天前({mtime.strftime('%Y-%m-%d')})"


def generate_report():
    """生成markdown报告，返回报告字符串。"""
    today = date.today().isoformat()
    lines = []
    lines.append(f"# 项目状态监控看板 — {today}")
    lines.append("")
    lines.append(f"> 自动生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"> 监控项目数：{len(PROJECTS)}")
    lines.append(f"> 由 `project_status_monitor.py` 生成（每天7点跑）")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 总览")
    lines.append("")
    lines.append("| 项目名 | 节点 | 代码最近修改 | 服务状态 | 测试状态 | 归档状态 | 健康分 |")
    lines.append("|--------|------|-------------|---------|---------|---------|--------|")

    summary = {"健康": 0, "注意": 0, "停摆": 0, "未知": 0}
    details = []

    for proj in PROJECTS:
        name = proj["name"]
        host = proj["host"]
        print(f"[monitor] 检查 {name} ({host})...", file=sys.stderr, flush=True)

        mtime = get_mtime(proj)
        svc_status, svc_detail = check_service(proj)
        test_status, test_detail = check_tests(proj)
        arch_status, arch_detail = check_archive(proj)
        score, max_score, level = calc_health_score(
            mtime, svc_status, test_status, arch_status
        )

        summary[level] = summary.get(level, 0) + 1

        mtime_str = fmt_mtime(mtime)
        svc_str = {
            "running": "✅在跑",
            "down": "❌没跑",
            "n/a": "—",
            "unreachable": "❓查询失败",
        }.get(svc_status, svc_detail)
        test_str = {
            "pass": "✅通过",
            "fail": "❌失败",
            "n/a": "—",
            "unreachable": "❓查询失败",
        }.get(test_status, test_detail)
        arch_str = {
            "archived": "✅已归档",
            "not_archived": "❌未归档",
            "unreachable": "❓查询失败",
        }.get(arch_status, arch_detail)
        score_str = f"{score}/{max_score} ({level})"

        lines.append(
            f"| {name} | {host} | {mtime_str} | {svc_str} | {test_str} | {arch_str} | {score_str} |"
        )

        details.append({
            "name": name,
            "host": host,
            "mtime": mtime,
            "mtime_str": mtime_str,
            "svc_status": svc_status,
            "svc_detail": svc_detail,
            "test_status": test_status,
            "test_detail": test_detail,
            "arch_status": arch_status,
            "arch_detail": arch_detail,
            "score": score,
            "max_score": max_score,
            "level": level,
        })

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 健康分布")
    lines.append("")
    lines.append(f"- 健康：{summary.get('健康', 0)}个")
    lines.append(f"- 注意：{summary.get('注意', 0)}个")
    lines.append(f"- 停摆：{summary.get('停摆', 0)}个")
    lines.append(f"- 未知：{summary.get('未知', 0)}个")
    lines.append("")

    # 列出需要关注的项目（排除纯因 unreachable 导致的）
    need_attention = []
    for d in details:
        if d["level"] not in ("停摆", "注意"):
            continue
        # 如果所有指标都是 unreachable，算"监控盲区"不算"需要关注"
        all_unreachable = (
            (d["svc_status"] in ("n/a", "unreachable") or d["svc_status"] == "running")
            and d["test_status"] in ("n/a", "unreachable")
            and d["arch_status"] == "unreachable"
            and d["mtime"] is None
        )
        if not all_unreachable:
            need_attention.append(d)

    if need_attention:
        lines.append("---")
        lines.append("")
        lines.append("## 需要关注的项目")
        lines.append("")
        for d in need_attention:
            lines.append(f"### {d['name']} ({d['host']}) — {d['level']} {d['score']}/{d['max_score']}")
            lines.append("")
            reasons = []
            mtime_naive = _to_naive(d["mtime"])
            if mtime_naive is None:
                # 区分"路径访问失败"和"远程不可达"
                if d["host"] == "103":
                    reasons.append("代码mtime远程不可达(SSH未配免密)")
                else:
                    reasons.append("代码路径访问失败")
            else:
                days = (datetime.now() - mtime_naive).total_seconds() / 86400
                if days > 30:
                    reasons.append(f"代码{int(days)}天没动")
            if d["svc_status"] == "down":
                reasons.append(d["svc_detail"])
            if d["test_status"] == "fail":
                reasons.append(d["test_detail"])
            if d["arch_status"] == "not_archived":
                reasons.append("未归档到Obsidian")
            if reasons:
                for r in reasons:
                    lines.append(f"- {r}")
            else:
                lines.append("- (无明确原因，可能是部分指标缺失)")
            lines.append("")

    # 监控说明
    lines.append("---")
    lines.append("")
    lines.append("## 监控说明")
    lines.append("")
    lines.append("> [!info] 101→103 SSH免密已配置")
    lines.append("> 101节点用 `~/.ssh/id_ed25519` 私钥 + `Administrator` 用户免密SSH到103，")
    lines.append("> 103上的项目（mindflow/react-flow-demo/资产管理器/记忆系统脚本/错误闭环插件-103）")
    lines.append("> 的**代码修改时间**、**测试状态**、**归档状态**都可以远程查询。")
    lines.append(">")
    lines.append("> **私钥位置**: `/home/simon/.ssh/id_ed25519`")
    lines.append("> **连接命令**: `ssh -i ~/.ssh/id_ed25519 Administrator@192.168.0.103`")
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## 详细说明")
    lines.append("")
    lines.append("### 健康分计算规则")
    lines.append("- 代码1周内修改过 +1分，1个月内 +0.5分，超1月 0分")
    lines.append("- 服务在跑 +1分，没跑 0分（无端口的 N/A）")
    lines.append("- 测试通过 +1分，没测试 N/A")
    lines.append("- 已归档到Obsidian +1分，没归档 0分")
    lines.append("- 评级：≥75%最高分=健康，≥50%=注意，<50%=停摆")
    lines.append("")
    lines.append("### 监控项目清单")
    lines.append("")
    for proj in PROJECTS:
        port_str = f"端口{proj['port']}" if proj.get("port") else "无端口"
        tests_str = "有测试" if proj.get("tests") else "无测试"
        lines.append(f"- **{proj['name']}** ({proj['host']}) — {port_str}, {tests_str}, 路径: `{proj['path']}`")
    lines.append("")

    return "\n".join(lines)


def sync_to_obsidian(report: str, today: str) -> bool:
    """把报告同步到103的Obsidian知识库（加frontmatter）。
    返回 True 表示成功，False 表示失败（不影响主流程）。

    流程：写临时文件 → scp到103的Obsidian目录 → 清理临时文件
    """
    import tempfile
    from pathlib import Path

    # 统计健康数
    healthy_count = report.count("(健康)")
    warning_count = report.count("(注意)")
    stopped_count = report.count("(停摆)")

    # Obsidian frontmatter
    frontmatter = (
        f"---\n"
        f"name: 项目状态监控-{today}\n"
        f"description: {today}项目状态监控看板报告\n"
        f"created: {today}\n"
        f"tags: [监控, 项目状态, 看板, 日报]\n"
        f"report_date: {today}\n"
        f"healthy: {healthy_count}\n"
        f"warning: {warning_count}\n"
        f"stopped: {stopped_count}\n"
        f"generator: project_status_monitor.py\n"
        f"source: 101节点自动生成\n"
        f"---\n\n"
    )

    obsidian_report = frontmatter + report
    obsidian_filename = f"项目状态监控-{today}.md"

    # 写临时文件
    tmp_path = Path(tempfile.gettempdir()) / obsidian_filename
    tmp_path.write_text(obsidian_report, encoding="utf-8")

    # scp到103的Obsidian目录
    # 目标路径：G:/Users/Administrator/Documents/BaiduSyncdisk/obsidian/10-AI互动库/03-服务监控/
    target_dir = "G:/Users/Administrator/Documents/BaiduSyncdisk/obsidian/10-AI互动库/03-服务监控"
    target = f"{SSH_USER_103}@{HOST_103}:{target_dir}/{obsidian_filename}"

    scp_cmd = f"scp -i {SSH_KEY} -o ConnectTimeout=10 -o BatchMode=yes -o StrictHostKeyChecking=no {shlex.quote(str(tmp_path))} {shlex.quote(target)}"
    rc, out, err = run_cmd(scp_cmd, timeout=30)

    # 清理临时文件
    tmp_path.unlink(missing_ok=True)

    return rc == 0


def main():
    """主入口。"""
    print(f"[monitor] 开始扫描，{datetime.now()}", file=sys.stderr, flush=True)

    # 确保报告目录存在
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    # 生成报告
    report = generate_report()

    # 写文件
    today = date.today().isoformat()
    report_path = REPORT_DIR / f"project-status-{today}.md"
    report_path.write_text(report, encoding="utf-8")

    print(f"[monitor] 报告已生成: {report_path}", file=sys.stderr, flush=True)

    # 同步到103的Obsidian知识库
    if sync_to_obsidian(report, today):
        print(f"[monitor] 已同步到Obsidian: 03-服务监控/项目状态监控-{today}.md", file=sys.stderr, flush=True)
    else:
        print(f"[monitor] Obsidian同步失败（不影响主流程）", file=sys.stderr, flush=True)

    print(f"[monitor] 完成，{datetime.now()}", file=sys.stderr, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
