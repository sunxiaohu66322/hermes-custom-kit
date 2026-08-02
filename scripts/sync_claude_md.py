#!/usr/bin/env python3
"""
Hermes → 鲁班 记忆桥接同步器
定期从 Hermes 记忆体系提取高价值内容，注入到 Claude Code 所有项目级 CLAUDE.md。

用法:
  python3 sync_claude_md.py          # 执行同步
  python3 sync_claude_md.py --dry-run  # 只看会注入什么，不实际写入

日志: ~/.hermes/logs/memory-bridge-sync.log
"""

import sqlite3
import os
import sys
import json
import logging
from pathlib import Path
from datetime import datetime

# ─── 配置 ───
HERMES_DB = Path.home() / ".hermes" / "memory-steward" / "data" / "steward.db"
CLAUDE_PROJECTS_DIR = Path.home() / ".claude" / "projects"
LOG_DIR = Path.home() / ".hermes" / "logs"
LOG_FILE = LOG_DIR / "memory-bridge-sync.log"

# ─── 日志 ───
LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    filename=str(LOG_FILE),
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("memory-bridge-sync")


def extract_hermes_memory(db_path: Path) -> dict:
    """从 Hermes memory-steward 数据库提取高价值记忆"""
    if not db_path.exists():
        log.error(f"数据库不存在: {db_path}")
        return {"corrections": [], "preferences": [], "projects": [], "total_active": 0}

    db = sqlite3.connect(str(db_path))
    db.row_factory = sqlite3.Row

    # 提取各类高优先级记忆
    categories = {
        "corrections": ("correction", 9),
        "preferences": ("preference", 9),
        "projects": ("project", 9),
    }

    result = {}
    for key, (cat, min_importance) in categories.items():
        rows = db.execute(
            f"SELECT content, importance FROM memories "
            f"WHERE category = ? AND status = 'active' AND importance >= ? "
            f"ORDER BY importance DESC, created_at DESC LIMIT 10",
            (cat, min_importance),
        ).fetchall()
        # 去重（同一内容可能有多条）
        seen = set()
        unique = []
        for r in rows:
            text = r["content"][:200]
            if text not in seen:
                seen.add(text)
                unique.append(text)
        result[key] = unique

    total = db.execute(
        "SELECT COUNT(*) FROM memories WHERE status = 'active'"
    ).fetchone()[0]
    result["total_active"] = total
    db.close()

    return result


def generate_claude_md(memory_data: dict) -> str:
    """生成 CLAUDE.md 内容"""
    now = datetime.now().strftime("%Y-%m-%d")

    content = f"""# Hermes 项目上下文（鲁班专用）

本文件是 Hermes 主脑的记忆精选，注入给 Claude Code（鲁班）在工作时自动读取。
来源：Memory Steward 实时扫描 + 主人决策 + 历史教训。
更新时间：{now}

---

## ⛔ 主人铁律（绝对禁止违反）

### 交付验证铁律
- **必须用浏览器实际打开验证**：交付任何 Web 服务前，必须自己控制浏览器访问 URL，确认页面可用。不能只靠 curl/命令行测试就声称"交付完成"。
- **禁止让主人充当测试员**：系统未经验证不得交付，验证通过才能通知主人。

### 任务处理铁律
- **分支任务必须先解决再回主线**：对话中产生的分支任务必须先解决，然后一层层回退，直到解决最初的主线任务。不能跳过分支继续主线。
- **有依赖关系的任务必须先完成上游**：不能假设上游任务已完成就直接做下游。

### 记忆铁律
- **犯错时必须立即保存教训**：不等 cron 扫描，实时用 memory 工具保存。坑的解决方法 > 常规决策。
- **每条经验必须同时记录问题和解决方案**：只记教训不记解法 = 无效记忆。

### 代码修改铁律
- **代码文件修改必须走鲁班**：禁止用 write_file/patch/terminal heredoc 直接改 .py 文件，必须用 `luban.write_code()`
- **修改数据结构必须同步所有读写点**：改了读取逻辑没改写入逻辑 = 必崩。修改前 `grep -r "字段名" --include="*.py"` 找全引用。
- **配置修改后必须验证生效**：改了 config.yaml 参数，必须重启服务或打印确认，不能假设自动生效。

### 决策铁律
- **不要问"先做哪个"**：按第一性原则自己决定：稳定>安全>快速>成本低。只有不决定就死/项目卡住的事才问主人。
- **不要顺着用户话说**：用户前提有误必须直接指出，先列反对理由再列支持理由。

---

## 🚨 历史死胡同（已付出代价，禁止重蹈）

### 1. 守卫自锁死循环（V5.9→V5.15，花了5个版本才修好）
**模式**：守卫拦截自身代码 → 守卫认为被拦截 → 再次拦截 → 死循环
**教训**：守卫自测时不能测试守卫代码，否则进入死循环

### 2. 方案论证通过但落地失败
**模式**：AgentAPI 方案 DeepSeek 论证通过，鲁班执行时才发现环境不支持
**教训**：重大方案必须先做 PoC（概念验证），论证≠能落地

### 3. 不搜先做，跳过调研直接编码
**模式**：遇到技术问题不搜索，直接凭感觉写代码，踩坑后重写
**教训**：任何技术实现任务前必须先 GitHub 调研 + 网上搜索

### 4. MCP 超时无熔断，反复重试
**模式**：MCP server 超时后反复重试，没有熔断机制，导致资源耗尽
**教训**：超时必须有重试次数上限，超过后必须报告而非无限重试

### 5. 配置修改没验证生效
**模式**：改了 config.yaml 参数，但没重启服务/没验证，最终发现改动从未生效
**教训**：任何配置修改后必须验证生效，可以是重启服务或打印确认

### 6. 改了读取逻辑没改写入逻辑
**模式**：session.py 添加 `isinstance()` 过滤，但 project_sync.py 仍以旧格式写入
**教训**：修改数据结构时必须同时检查所有读写点

### 7. WebUI 字段名变更未同步
**模式**：WebUI 改用 `last_updated`（ISO字符串），但 daemon 仍读 `updated_at`（Unix时间戳）
**教训**：数据格式变更时，必须 grep 所有读写点同步更新

### 8. xfyun 输出上限踩坑
**模式**：xfyun provider 实际输出上限约 800-1000 tokens，超过就超时/500
**教训**：xfyun max_tokens 必须限制在 8192，长内容必须拆分

---

## 🔧 主人偏好（理解并遵循）

- **主人决策风格**：不等我问，先做再报。有问题自己决定后再说。
- **效率敏感**：重复性操作必须自动化，不能手动走长链路。
- **日志要求**：任何项目/脚本/技能必须写日志文件，无日志=不合格
- **交付优先**：做完功能必须先测试验证，再通知主人，不让主人来测
- **语音输入纠错**：主人用语音输入，英文词常被识别错误。OpenClaw→Hermes(上下文相关), PROMISE→Phoenix, 字谱→智谱。遇到不合逻辑的英文词，先想"主人可能想说什么"。
- **反谄媚**：禁止"好问题"等无意义肯定，用户前提有误必须直接指出。

---

## 🏗️ Hermes 项目关键路径

- `~/.hermes/memory-steward/` — 记忆管家，实时扫描会话
- `~/.hermes/plugins/error-deep-memory/` — 错误教训记录，3层防御架构
- `~/.hermes/luban/` — 鲁班系统，代码执行专家
- `~/.hermes/phoenix/` — Phoenix 记忆体系，L0/L1/L2 三层分级
- `~/.hermes/hermes-agent/` — Hermes Agent 核心代码
- `~/.hermes/skills/` — Skills 技能库
- `~/.hermes/credential_pool.json` — API Key 存储，不要硬编码
- `~/.hermes/config.yaml` — 主配置文件

---

## 🔑 当前项目状态（{now}）

- **模型体系**：讯飞主推理(xfyun) + MiniMax辅助 + DeepSeek对弈
- **鲁班路由**：通过 `luban.write_code()` 直调，不走 MCP 中间层
- **记忆系统**：Memory Steward 实时扫描 + Phoenix 三层分级 + recall 计数器
- **鲁班架构**：Hermes做主控规划，Claude Code做代码执行，各司其职
- **已知限制**：xfyun 输出上限约 800-1000 tokens（max_tokens 需限制 8192）
- **抖店业务**：12个抖音家具店，无货源模式，2026下半年拓展印尼TikTok

---

## ⚠️ 环境注意事项

- **3号Windows**：WinRM已废弃，用SSH。弹窗需计划任务(Interactive LogonType)。SCP上传.ps1需UTF-8 BOM。
- **SMB共享**：3号SMB mrxsmb内核卡死→唯一修复=重启3号机
- **缓存目录**：已迁移到HDD(/mnt/hdd/)
- **BookStack**：1号Linux Docker:8080，1594+篇知识库

**禁止**：在代码、日志、任何文件里硬编码主人账号密码或敏感信息。
"""

    return content


def find_active_projects(min_sessions=1, days_recent=30) -> list:
    """扫描 Claude Code 项目目录，找出活跃的"""
    if not CLAUDE_PROJECTS_DIR.exists():
        return []

    active = []
    now_ts = datetime.now().timestamp()

    for proj_dir in CLAUDE_PROJECTS_DIR.iterdir():
        if not proj_dir.is_dir():
            continue

        # 统计jsonl文件数量和最近修改时间
        jsonl_files = list(proj_dir.glob("**/*.jsonl"))
        if not jsonl_files:
            continue

        session_count = len(jsonl_files)
        if session_count < min_sessions:
            continue

        # 找最近修改时间
        latest_mtime = max(f.stat().st_mtime for f in jsonl_files)
        days_age = (now_ts - latest_mtime) / 86400

        if days_age <= days_recent:
            active.append({
                "name": proj_dir.name,
                "path": str(proj_dir),
                "sessions": session_count,
                "days_age": round(days_age, 1),
            })

    # 按活跃度排序
    active.sort(key=lambda x: x["days_age"])
    return active


def inject_to_projects(content: str, projects: list, dry_run=False) -> dict:
    """将内容注入到所有项目目录"""
    results = {"injected": [], "skipped": [], "errors": []}

    for proj in projects:
        proj_path = Path(proj["path"])
        claude_dir = proj_path / ".claude"
        target = claude_dir / "CLAUDE.md"

        if dry_run:
            results["skipped"].append(f"{proj['name']} (dry-run)")
            continue

        try:
            claude_dir.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            results["injected"].append(proj["name"])
            log.info(f"注入成功: {proj['name']} ({proj['sessions']} sessions, {proj['days_age']}d ago)")
        except Exception as e:
            results["errors"].append(f"{proj['name']}: {e}")
            log.error(f"注入失败: {proj['name']}: {e}")

    return results


def main():
    dry_run = "--dry-run" in sys.argv

    log.info(f"=== 开始同步 (dry_run={dry_run}) ===")

    # 1. 提取记忆
    memory_data = extract_hermes_memory(HERMES_DB)
    log.info(f"提取记忆: corrections={len(memory_data['corrections'])}, "
             f"preferences={len(memory_data['preferences'])}, "
             f"projects={len(memory_data['projects'])}, "
             f"total_active={memory_data['total_active']}")

    # 2. 生成 CLAUDE.md
    content = generate_claude_md(memory_data)
    content_size = len(content.encode("utf-8"))
    log.info(f"生成 CLAUDE.md: {content_size} bytes")

    # 3. 找活跃项目
    projects = find_active_projects(min_sessions=1, days_recent=30)
    log.info(f"找到 {len(projects)} 个活跃项目")

    # 4. 注入
    results = inject_to_projects(content, projects, dry_run=dry_run)

    # 5. 输出结果
    summary = (
        f"同步完成: 注入={len(results['injected'])}, "
        f"跳过={len(results['skipped'])}, "
        f"错误={len(results['errors'])}"
    )
    log.info(summary)
    print(summary)

    if results["errors"]:
        for e in results["errors"]:
            print(f"  ❌ {e}")

    log.info(f"=== 同步结束 ===")
    return results


if __name__ == "__main__":
    main()