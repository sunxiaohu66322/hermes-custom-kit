"""error_constraints — SQLite CRUD for error-deep-memory plugin.

Stores error constraints (lessons learned from mistakes) and provides
query/match/archive operations for the three-layer defense system.
"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
import time
import uuid
from contextlib import contextmanager
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# DB path: alongside this plugin
_DB_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(_DB_DIR, "error_constraints.db")

# Limits
MAX_CONFIRMED = 100
TOP_N = 5
MAX_MATCH = 2  # extra matched constraints beyond top-N

# High-risk failure classes that participate in pre_tool_call blocking even when archived
HIGH_RISK_CLASSES = frozenset({
    "data_loss", "file_corruption", "bypass_safety",
    "logic_corruption", "infinite_loop",
})

# Correction keywords (Chinese) — used to detect user corrections
_CORRECTION_KEYWORDS = (
    "不对", "错了", "不要这样", "又犯了", "我说过了",
    "不是这个", "别再", "不要再", "错啦", "搞错了",
    "你怎么又", "告诉过你", "记住了", "别忘了",
    "wrong", "incorrect", "stop doing", "don't do",
)

# Agent self-correction keywords
_SELF_CORRECTION_KEYWORDS = (
    "我之前犯了", "我又犯了", "这个错误之前",
    "重复了之前的", "又重复了",
)

# Instruction failure keywords
_INSTRUCTION_FAILURE_KEYWORDS = (
    "你又没做", "说了多少次", "怎么还", "第三遍",
    "三次了", "反复说",
)


# ---------------------------------------------------------------------------
# DB init
# ---------------------------------------------------------------------------

def _get_db() -> sqlite3.Connection:
    """Get a connection with WAL mode for concurrency."""
    conn = sqlite3.connect(DB_PATH, timeout=5)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=3000")
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def _db():
    conn = _get_db()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create tables if they don't exist."""
    with _db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS constraints (
                id TEXT PRIMARY KEY,
                content TEXT NOT NULL,
                why_bad TEXT,
                better_alternative TEXT,
                failure_class TEXT NOT NULL DEFAULT 'other',
                severity TEXT NOT NULL DEFAULT 'high',
                source TEXT NOT NULL DEFAULT 'user_correction',
                status TEXT NOT NULL DEFAULT 'confirmed',
                evidence TEXT,
                source_session TEXT,
                created_at REAL NOT NULL,
                last_reminded_at REAL,
                remind_count INTEGER DEFAULT 0,
                repeat_count INTEGER DEFAULT 0,
                violation_count INTEGER DEFAULT 0,
                superseded_by TEXT
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_constraints_status
            ON constraints(status)
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_constraints_severity
            ON constraints(severity)
        """)

        # Per-session suspension tracking (in-memory only, but we persist for cross-session)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS session_suspensions (
                constraint_id TEXT NOT NULL,
                session_id TEXT NOT NULL,
                suspend_count INTEGER DEFAULT 1,
                PRIMARY KEY (constraint_id, session_id),
                FOREIGN KEY (constraint_id) REFERENCES constraints(id)
            )
        """)
        logger.info("[error-deep-memory] DB initialized at %s", DB_PATH)


# ---------------------------------------------------------------------------
# CRUD
# ---------------------------------------------------------------------------

def add_constraint(
    content: str,
    failure_class: str = "other",
    severity: str = "high",
    source: str = "user_correction",
    why_bad: str = "",
    better_alternative: str = "",
    evidence: str = "",
    source_session: str = "",
) -> str:
    """Add a new error constraint. Returns the constraint ID."""
    cid = f"err_{uuid.uuid4().hex[:12]}"
    now = time.time()
    with _db() as conn:
        conn.execute(
            """INSERT INTO constraints
               (id, content, why_bad, better_alternative, failure_class,
                severity, source, status, evidence, source_session,
                created_at, last_reminded_at, remind_count, repeat_count, violation_count)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'confirmed', ?, ?, ?, ?, 0, 0, 0)""",
            (cid, content, why_bad, better_alternative, failure_class,
             severity, source, evidence, source_session, now, now),
        )
    logger.info("[error-deep-memory] Added constraint %s: %s [%s/%s]",
                cid, content[:60], severity, failure_class)
    return cid


def get_constraint(cid: str) -> Optional[Dict[str, Any]]:
    with _db() as conn:
        row = conn.execute(
            "SELECT * FROM constraints WHERE id = ?", (cid,)
        ).fetchone()
        return dict(row) if row else None


def update_constraint(cid: str, **fields) -> bool:
    """Update specific fields of a constraint."""
    if not fields:
        return False
    allowed = {
        "content", "why_bad", "better_alternative", "failure_class",
        "severity", "status", "evidence", "superseded_by",
    }
    updates = {k: v for k, v in fields.items() if k in allowed}
    if not updates:
        return False
    set_clause = ", ".join(f"{k} = ?" for k in updates)
    vals = list(updates.values()) + [cid]
    with _db() as conn:
        cur = conn.execute(
            f"UPDATE constraints SET {set_clause} WHERE id = ?", vals
        )
        return cur.rowcount > 0


def delete_constraint(cid: str) -> bool:
    with _db() as conn:
        cur = conn.execute("DELETE FROM constraints WHERE id = ?", (cid,))
        return cur.rowcount > 0


# ---------------------------------------------------------------------------
# Query: top-N for pre_llm_call injection
# ---------------------------------------------------------------------------

def get_top_constraints(limit: int = TOP_N) -> List[Dict[str, Any]]:
    """Get top constraints for injection into LLM context.

    Priority:
    1. severity=critical first (max 3, by last_reminded_at ASC)
    2. severity=high by last_reminded_at ASC
    3. Fill remaining with normal
    Total capped at `limit`.
    """
    with _db() as conn:
        rows = conn.execute(
            """SELECT * FROM constraints
               WHERE status = 'confirmed'
               ORDER BY
                 CASE severity
                   WHEN 'critical' THEN 0
                   WHEN 'high' THEN 1
                   WHEN 'normal' THEN 2
                   ELSE 3
                 END,
                 last_reminded_at ASC NULLS FIRST
               LIMIT ?""",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_critical_high_for_block() -> List[Dict[str, Any]]:
    """Get all critical + high-risk archived constraints for pre_tool_call blocking."""
    with _db() as conn:
        rows = conn.execute(
            """SELECT * FROM constraints
               WHERE (status = 'confirmed' AND severity IN ('critical', 'high'))
                  OR (status = 'archived' AND severity = 'high'
                      AND failure_class IN ({placeholders}))""".format(
                placeholders=", ".join("?" * len(HIGH_RISK_CLASSES))
            ),
            tuple(HIGH_RISK_CLASSES),
        ).fetchall()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Matching: find constraints relevant to current context
# ---------------------------------------------------------------------------

def match_constraints(text: str, include_archived: bool = True) -> List[Dict[str, Any]]:
    """Find constraints whose content/why_bad keywords appear in text.

    Simple keyword matching — checks if significant words from constraint
    content appear in the input text (case-insensitive).
    """
    if not text or len(text) < 5:
        return []

    text_lower = text.lower()
    statuses = "('confirmed', 'archived')" if include_archived else "('confirmed')"

    with _db() as conn:
        rows = conn.execute(
            f"SELECT * FROM constraints WHERE status IN {statuses}"
        ).fetchall()

    matched = []
    for row in rows:
        r = dict(row)
        # Extract keywords from content (split by common delimiters)
        keywords = _extract_keywords(r["content"] + " " + (r.get("why_bad") or ""))
        if not keywords:
            continue
        # Check if any keyword appears in text
        hits = sum(1 for kw in keywords if kw in text_lower)
        if hits >= 2 or (hits >= 1 and len(keywords) <= 3):
            matched.append(r)

    return matched


def _extract_keywords(text: str) -> List[str]:
    """Extract meaningful keywords from constraint text."""
    import re
    # Split on common delimiters, keep words >= 2 chars
    words = re.findall(r'[\u4e00-\u9fff]+|[a-zA-Z_]{3,}', text.lower())
    # Filter out common stop words
    stop = {"的", "是", "在", "了", "和", "与", "或", "不", "要", "把", "被",
            "the", "and", "for", "that", "this", "with", "from", "must"}
    return [w for w in words if w not in stop and len(w) >= 2]


# ---------------------------------------------------------------------------
# Counters
# ---------------------------------------------------------------------------

def increment_remind(cid: str) -> None:
    """Increment remind_count and update last_reminded_at (three-source trigger only)."""
    now = time.time()
    with _db() as conn:
        conn.execute(
            """UPDATE constraints
               SET remind_count = remind_count + 1,
                   repeat_count = repeat_count + 1,
                   last_reminded_at = ?
               WHERE id = ?""",
            (now, cid),
        )


def increment_violation(cid: str) -> None:
    """Increment violation_count (only when pre_tool_call actually blocks)."""
    with _db() as conn:
        conn.execute(
            "UPDATE constraints SET violation_count = violation_count + 1 WHERE id = ?",
            (cid,),
        )


# ---------------------------------------------------------------------------
# Archive
# ---------------------------------------------------------------------------

def archive_check() -> List[str]:
    """Check and archive eligible constraints.

    Archive conditions: remind_count > 20 AND >90 days since last_reminded
    AND severity != 'critical'.
    Returns list of archived constraint IDs.
    """
    now = time.time()
    threshold = now - (90 * 86400)  # 90 days
    archived = []
    with _db() as conn:
        rows = conn.execute(
            """SELECT id FROM constraints
               WHERE status = 'confirmed'
                 AND severity != 'critical'
                 AND remind_count > 20
                 AND last_reminded_at < ?""",
            (threshold,),
        ).fetchall()
        for row in rows:
            conn.execute(
                "UPDATE constraints SET status = 'archived' WHERE id = ?",
                (row["id"],),
            )
            archived.append(row["id"])
            logger.info("[error-deep-memory] Archived constraint %s", row["id"])
    return archived


def unarchive(cid: str) -> bool:
    """Unarchive a constraint (if agent still makes the error)."""
    with _db() as conn:
        cur = conn.execute(
            "UPDATE constraints SET status = 'confirmed', remind_count = 0 WHERE id = ?",
            (cid,),
        )
        return cur.rowcount > 0


# ---------------------------------------------------------------------------
# Suspension (session-scoped for archived constraints)
# ---------------------------------------------------------------------------

def suspend_constraint(cid: str, session_id: str) -> int:
    """Suspend an archived constraint for this session. Returns suspend count."""
    with _db() as conn:
        conn.execute(
            """INSERT INTO session_suspensions (constraint_id, session_id, suspend_count)
               VALUES (?, ?, 1)
               ON CONFLICT(constraint_id, session_id)
               DO UPDATE SET suspend_count = suspend_count + 1""",
            (cid, session_id),
        )
        row = conn.execute(
            "SELECT suspend_count FROM session_suspensions WHERE constraint_id = ? AND session_id = ?",
            (cid, session_id),
        ).fetchone()
        return row["suspend_count"] if row else 1


def is_suspended(cid: str, session_id: str) -> bool:
    """Check if a constraint is suspended for this session."""
    with _db() as conn:
        row = conn.execute(
            "SELECT suspend_count FROM session_suspensions WHERE constraint_id = ? AND session_id = ?",
            (cid, session_id),
        ).fetchone()
        return row is not None and row["suspend_count"] >= 2


def clear_session_suspensions(session_id: str) -> None:
    """Clear all suspensions for a session (called on session end)."""
    with _db() as conn:
        conn.execute(
            "DELETE FROM session_suspensions WHERE session_id = ?",
            (session_id,),
        )


def get_repeatedly_suspended() -> List[Dict[str, Any]]:
    """Find constraints suspended in 3+ consecutive sessions."""
    with _db() as conn:
        rows = conn.execute(
            """SELECT constraint_id, COUNT(DISTINCT session_id) as session_count
               FROM session_suspensions
               WHERE suspend_count >= 2
               GROUP BY constraint_id
               HAVING session_count >= 3"""
        ).fetchall()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Severity upgrade
# ---------------------------------------------------------------------------

def try_upgrade_severity(cid: str) -> Optional[str]:
    """Try to upgrade severity. Returns new severity or None if already max."""
    c = get_constraint(cid)
    if not c:
        return None
    current = c["severity"]
    if current == "critical":
        return None  # already max
    new_severity = {"normal": "high", "high": "critical"}.get(current, "high")
    update_constraint(cid, severity=new_severity)
    logger.info("[error-deep-memory] Upgraded %s: %s → %s", cid, current, new_severity)
    return new_severity


# ---------------------------------------------------------------------------
# Correction detection (called from pre_llm_call with user message)
# ---------------------------------------------------------------------------

def detect_correction(user_message: str) -> Dict[str, Any]:
    """Detect if user message contains a correction.

    Returns:
        {"detected": True/False, "type": "user_correction"/"self_correction"/"instruction_failure"}
    """
    if not user_message:
        return {"detected": False, "type": None}

    msg = user_message.lower()

    # Check instruction failure first (most severe)
    for kw in _INSTRUCTION_FAILURE_KEYWORDS:
        if kw in msg:
            return {"detected": True, "type": "instruction_failure"}

    # Check user correction
    for kw in _CORRECTION_KEYWORDS:
        if kw in msg:
            return {"detected": True, "type": "user_correction"}

    # Check self-correction
    for kw in _SELF_CORRECTION_KEYWORDS:
        if kw in msg:
            return {"detected": True, "type": "self_correction"}

    return {"detected": False, "type": None}


# ---------------------------------------------------------------------------
# Format for injection
# ---------------------------------------------------------------------------

def format_for_injection(constraints: List[Dict[str, Any]], matched: List[Dict[str, Any]] = None) -> str:
    """Format constraints for pre_llm_call context injection.

    Output format:
    ## ⛔ 错误教训·勿再犯
    1. [critical] content → better_alternative
    2. [high] content → better_alternative
    """
    if not constraints and not matched:
        return ""

    lines = ["## ⛔ 错误教训·勿再犯"]
    seen_ids = set()

    # Top-N constraints
    for i, c in enumerate(constraints, 1):
        alt = f" → {c['better_alternative']}" if c.get("better_alternative") else ""
        lines.append(f"{i}. [{c['severity']}] {c['content']}{alt}")
        seen_ids.add(c["id"])

    # Matched constraints (not in top-N)
    if matched:
        for c in matched:
            if c["id"] in seen_ids:
                continue
            prefix = "[已归档·注意]" if c["status"] == "archived" else ""
            alt = f" → {c['better_alternative']}" if c.get("better_alternative") else ""
            lines.append(f"  {prefix} [{c['severity']}] {c['content']}{alt}")
            seen_ids.add(c["id"])

    return "\n".join(lines)


def format_for_education(c: Dict[str, Any]) -> str:
    """Format a single constraint for transform_tool_result education."""
    alt = f" 正确做法：{c['better_alternative']}" if c.get("better_alternative") else ""
    return f"\n\n⚠️ [错误教训] {c['content']}{alt}（已违反{c['violation_count']}次）"


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------

def get_stats() -> Dict[str, Any]:
    """Get constraint statistics."""
    with _db() as conn:
        total = conn.execute("SELECT COUNT(*) as c FROM constraints").fetchone()["c"]
        confirmed = conn.execute(
            "SELECT COUNT(*) as c FROM constraints WHERE status = 'confirmed'"
        ).fetchone()["c"]
        archived = conn.execute(
            "SELECT COUNT(*) as c FROM constraints WHERE status = 'archived'"
        ).fetchone()["c"]
        critical = conn.execute(
            "SELECT COUNT(*) as c FROM constraints WHERE severity = 'critical' AND status = 'confirmed'"
        ).fetchone()["c"]
    return {
        "total": total,
        "confirmed": confirmed,
        "archived": archived,
        "critical": critical,
        "db_path": DB_PATH,
    }


# Init on import
init_db()
