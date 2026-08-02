#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""memory.py — 统一记忆读写封装（v2 Step 4 核心）

所有 AI agent 读写记忆系统都应通过本模块，不直接操作文件。
封装了：原子写入、文件锁、格式校验、L0 容量检查、索引更新、日志双写。

用法:
    from memory import Memory
    mem = Memory()
    mem.write_capsule("codex-sandbox-fix", "触发:...", "判断:...", "行动:...", "避坑:...")
    mem.append_archive("Codex Desktop", "修复沙箱", ["改config.toml","验证"], ["待办:无"])
    mem.read_index()
    mem.health()
"""
from __future__ import annotations

import sys
import os
from pathlib import Path
from datetime import date, datetime

# 路径自适应：WSL原生 / Windows I盘
# 2026-07-29 迁移: Hermes 全部迁入 WSL, 原生路径优先
if sys.platform == "win32":
    HERMES_ROOT = Path(r"/home/simon/.hermes")
else:
    # WSL 原生路径优先（已迁移），I盘作为fallback
    _wsl_native = Path("/home/simon/.hermes")
    _i_drive = Path("/home/simon/.hermes")
    HERMES_ROOT = _wsl_native if _wsl_native.exists() else _i_drive

MEMORIES_DIR = HERMES_ROOT / "memories"
ARCHIVE_FILE = HERMES_ROOT / "memories" / "shared-session-archive.md"
INDEX_FILE = HERMES_ROOT / "memories" / "INDEX.md"
TRASH_DIR = HERMES_ROOT / "memories" / "trash"
PENDING_DIR = HERMES_ROOT / "memories" / "pending"
DAILY_DIR = HERMES_ROOT / "memories" / "daily"
SCRIPTS_DIR = HERMES_ROOT / "scripts" / "memory"

# 把 scripts 目录加入 path 以导入同级模块
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


class Memory:
    """统一记忆读写接口"""

    def __init__(self):
        for d in [MEMORIES_DIR, TRASH_DIR, PENDING_DIR, DAILY_DIR]:
            d.mkdir(parents=True, exist_ok=True)

    # ---- L1 胶囊写入 ----

    def write_capsule(
        self,
        keyword: str,
        trigger: str,
        judgment: str,
        action: str,
        pitfall: str = "",
        detail: str = "",
        decay_type: str = "derived",
        tags: list = None,
        agent_source: str = "",
    ) -> Path:
        """写入一条 L1 经验胶囊

        流程: distill 生成骨架 → validate 校验 → atomic_write 写入 → 更新 INDEX
        返回: 胶囊文件路径
        """
        from mem_lock import atomic_write
        from file_lock import with_index_lock

        # 生成胶囊内容
        today = date.today().isoformat()
        tags_str = str(tags or [])

        capsule = f"""---
name: {keyword}
description: {judgment[:80]}
created: {today}
decayType: {decay_type}
tags: {tags_str}
source: {agent_source}
---

## [{keyword}] {trigger}

- 触发: {trigger}
- 判断: {judgment}
- 行动: {action}
- 避坑: {pitfall or '无'}
- 详情->: {detail or 'memos:tr_<trace_id>'}

<!-- 提炼自 {today} 会话。单条<=500字节，超长请拆分或下沉详情层。 -->
"""
        # 校验(用 validate_capsule 的 parse_capsules + validate_one 组合)
        # ponytail: 复用现有校验器,不重写
        filepath = MEMORIES_DIR / f"{keyword}.md"
        try:
            from validate_capsule import parse_capsules, validate_one, is_capsule_block
            errors, warnings = [], []
            capsules = parse_capsules(capsule)
            validated = False
            for kw, title, body in capsules:
                if not is_capsule_block(body):
                    continue
                validate_one(kw, title, body, errors, warnings)
                validated = True
            if not validated:
                errors.append(f"[{keyword}] 未找到合规胶囊块(需含触发+行动字段)")
            if errors:
                # 校验不过，写草稿区不阻塞写入
                draft = PENDING_DIR / f"{keyword}.md"
                draft.write_text(capsule, encoding="utf-8")
                print(f"WARN: 胶囊校验不过({len(errors)}处错误)，已写入草稿区: {draft}")
                for e in errors:
                    print(f"  ❌ {e}")
                return draft
            for w in warnings:
                print(f"  ⚠ {w}")
        except Exception as e:
            print(f"WARN: 校验跳过({e})，直接写入")

        # 原子写入
        atomic_write(str(filepath), capsule)
        print(f"OK: 胶囊写入 {filepath}")

        # 更新 INDEX
        self._append_index(keyword, trigger, filepath.name)

        # 日记双写
        self._daily_mirror(capsule)

        return filepath

    # ---- 归档追加 ----

    def append_archive(
        self,
        agent: str,
        topic: str,
        completed: list,
        pending: list = None,
        files: list = None,
        notes: str = "无",
        session_id: str = "",
    ) -> None:
        """追加一条会话归档到 shared-session-archive.md"""
        from mem_lock import atomic_append

        now = datetime.now()
        entry = f"""
## {now.strftime('%Y-%m-%d')} | {agent} | {topic}

**Agent**: {agent}
**时间**: {now.strftime('%Y-%m-%d %H:%M:%S')}
**Session ID**: {session_id or '(无)'}

### 完成事项
"""
        for item in (completed or []):
            entry += f"- {item}\n"

        entry += "\n### 关键决策/新规则\n- (见胶囊)\n"

        entry += "\n### 涉及文件\n"
        for f in (files or []):
            entry += f"- {f}\n"

        entry += "\n### 待办/未完成\n"
        for p in (pending or ["无"]):
            entry += f"- {p}\n"

        entry += f"\n### 给其他 Agent 的备注\n- {notes}\n"

        atomic_append(str(ARCHIVE_FILE), entry)
        print(f"OK: 归档追加到 {ARCHIVE_FILE}")

    # ---- 读取 ----

    def read_index(self) -> str:
        """读取 INDEX.md 内容"""
        try:
            return INDEX_FILE.read_text(encoding="utf-8")
        except FileNotFoundError:
            return "(INDEX.md 不存在)"

    def read_archive_recent(self, n: int = 5) -> str:
        """读取最近 n 条归档记录"""
        try:
            content = ARCHIVE_FILE.read_text(encoding="utf-8")
            entries = content.split("\n## ")
            # 第一段是头部，跳过
            entries = entries[1:] if len(entries) > 1 else entries
            return "\n## ".join(entries[-n:])
        except FileNotFoundError:
            return "(无归档记录)"

    # ---- v2.1: 使用追踪 ----

    def hit(self, capsule_name: str) -> bool:
        """记录胶囊被使用（hit_count+1, 更新last_hit）

        线程安全：用 mem_lock 的 file_lock 保护读改写事务。
        返回: True=成功, False=文件不存在
        """
        import re
        from mem_lock import atomic_write, _acquire_lock, _release_lock

        # 支持带或不带.md后缀
        if not capsule_name.endswith(".md"):
            capsule_name = capsule_name + ".md"
        filepath = MEMORIES_DIR / capsule_name
        if not filepath.exists():
            return False

        lock_path = str(filepath) + ".hit.lock"
        lock = _acquire_lock(lock_path)
        if not lock:
            return False
        try:
            content = filepath.read_text(encoding="utf-8")
            today = date.today().isoformat()

            # 读当前hit_count
            m = re.search(r'^hit_count:\s*(\d+)', content, re.MULTILINE)
            current = int(m.group(1)) if m else 0
            new_count = current + 1

            if m:
                # 更新hit_count和last_hit
                content = re.sub(r'^hit_count:\s*\d+', f'hit_count: {new_count}', content, flags=re.MULTILINE)
                if re.search(r'^last_hit:', content, re.MULTILINE):
                    content = re.sub(r'^last_hit:\s*\S+', f'last_hit: {today}', content, flags=re.MULTILINE)
                else:
                    content = re.sub(r'^tags:', f'last_hit: {today}\ntags:', content, flags=re.MULTILINE)
            else:
                # 没有hit_count字段，在frontmatter中插入
                content = re.sub(r'^tags:', f'hit_count: {new_count}\nlast_hit: {today}\ntags:', content, flags=re.MULTILINE)

            atomic_write(str(filepath), content)
            return True
        except Exception as e:
            print(f"WARN: hit() failed for {capsule_name}: {e}")
            return False
        finally:
            _release_lock(lock)

    # ---- v2.1: 去重写入 (ADD/UPDATE/DELETE/NOOP) ----

    def write_capsule_dedup(
        self, keyword: str, trigger: str, judgment: str,
        action: str, pitfall: str = "", detail: str = "",
        decay_type: str = "derived", tags: list = None,
        agent_source: str = "",
    ) -> tuple:
        """写入胶囊，带FTS去重。返回 (operation, path)

        操作类型: ADD(新增) / UPDATE(更新) / DELETE(需手动删旧的) / NOOP(已存在)
        """
        # 从description提取搜索关键词
        search_terms = [w for w in judgment.split() if len(w) > 2][:5]
        if not search_terms:
            search_terms = [keyword]

        # FTS搜索同类胶囊
        matches = self._fts_search_capsules(search_terms)

        if not matches:
            # 无命中 → ADD
            path = self.write_capsule(keyword, trigger, judgment, action, pitfall, detail, decay_type, tags, agent_source)
            return "ADD", path

        # 有命中 → 检查相似度
        best_match = matches[0]
        if best_match["similarity"] > 0.85:
            # 高相似度 → NOOP
            return "NOOP", Path(best_match["path"])
        elif best_match["similarity"] > 0.5:
            # 中等相似 → UPDATE (更新避坑区)
            self._update_capsule_pitfall(best_match["path"], pitfall)
            return "UPDATE", Path(best_match["path"])
        else:
            # 低相似 → ADD
            path = self.write_capsule(keyword, trigger, judgment, action, pitfall, detail, decay_type, tags, agent_source)
            return "ADD", path

    def _fts_search_capsules(self, terms: list) -> list:
        """用Memos DB的traces_fts搜索同类胶囊"""
        import sqlite3
        db_path = "/home/simon/.hermes/memos-plugin/data/memos.db"
        if not Path(db_path).exists():
            return []

        try:
            conn = sqlite3.connect(db_path)
            cur = conn.cursor()
            # FTS5搜索
            query = " ".join(terms)
            rows = cur.execute(
                "SELECT id, substr(summary,1,200) FROM traces_fts WHERE traces_fts MATCH ? ORDER BY rank LIMIT 5",
                (query,)
            ).fetchall()
            conn.close()

            results = []
            for row in rows:
                results.append({
                    "path": f"memos:tr_{row[0]}",
                    "similarity": 0.6,  # FTS不提供相似度分数，用0.6作为中值
                    "summary": row[1],
                })
            return results
        except Exception:
            return []

    def _update_capsule_pitfall(self, path: str, new_pitfall: str):
        """更新胶囊的避坑区"""
        from mem_lock import atomic_write
        try:
            content = Path(path).read_text(encoding="utf-8")
            # 在避坑区追加新的避坑条目
            if "- 避坑:" in content or "- 避坑：" in content:
                replacement = "- 避坑: " + new_pitfall + chr(10) + "  - "
                content = content.replace("- 避坑:", replacement, 1)
                atomic_write(path, content)
        except Exception:
            pass
    # ---- 健康检查 ----

    def health(self) -> dict:
        """快速健康检查"""
        from pathlib import Path

        result = {
            "memories_count": len(list(MEMORIES_DIR.glob("*.md"))),
            "archive_exists": ARCHIVE_FILE.exists(),
            "index_exists": INDEX_FILE.exists(),
            "trash_count": len(list(TRASH_DIR.glob("*.md"))) if TRASH_DIR.exists() else 0,
            "pending_count": len(list(PENDING_DIR.glob("*.md"))) if PENDING_DIR.exists() else 0,
            "daily_count": len(list(DAILY_DIR.glob("*.md"))) if DAILY_DIR.exists() else 0,
        }

        # L0 容量
        try:
            from validate_l0 import get_l0_usage
            result["l0"] = get_l0_usage()
        except Exception:
            pass

        return result

    # ---- 内部方法 ----

    def _append_index(self, keyword: str, desc: str, filename: str):
        """追加到 INDEX.md（带文件锁）"""
        from file_lock import with_index_lock

        entry = f"| {keyword} | {desc[:40]} | {filename} |\n"

        try:
            with with_index_lock():
                content = INDEX_FILE.read_text(encoding="utf-8") if INDEX_FILE.exists() else ""
                # 找到合适的分类表末尾追加
                # 简单策略：追加到最后一个表格末尾
                INDEX_FILE.write_text(content + entry, encoding="utf-8")
        except Exception as e:
            print(f"WARN: 索引更新失败({e})，胶囊已写入但索引未更新")

    def _daily_mirror(self, content: str):
        """日记双写"""
        try:
            today = date.today().isoformat()
            daily_file = DAILY_DIR / f"{today}.md"
            from mem_lock import atomic_append
            atomic_append(str(daily_file), content + "\n---\n")
        except Exception as e:
            print(f"WARN: 日记双写失败({e})")


# ---- CLI 入口 ----
if __name__ == "__main__":
    import json

    mem = Memory()

    if len(sys.argv) < 2:
        print("用法: memory.py [health|index|archive|write]")
        sys.exit(0)

    cmd = sys.argv[1]

    if cmd == "health":
        h = mem.health()
        print(json.dumps(h, ensure_ascii=False, indent=2, default=str))

    elif cmd == "index":
        print(mem.read_index())

    elif cmd == "archive":
        print(mem.read_archive_recent())

    elif cmd == "write":
        if len(sys.argv) < 6:
            print("用法: memory.py write <keyword> <trigger> <judgment> <action> [pitfall] [detail]")
            sys.exit(1)
        kw, trg, jud, act = sys.argv[2:6]
        pit = sys.argv[6] if len(sys.argv) > 6 else ""
        det = sys.argv[7] if len(sys.argv) > 7 else ""
        path = mem.write_capsule(kw, trg, jud, act, pit, det, agent_source="cli")
        print(f"写入完成: {path}")

    else:
        print(f"未知命令: {cmd}")
        sys.exit(1)
