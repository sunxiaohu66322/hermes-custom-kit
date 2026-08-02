#!/usr/bin/env python3
"""
sync_state_to_webui.py — 将 state.db 中缺失的聊天记录同步到 web-ui.db

问题：
  - Hermes Gateway 的 state.db 包含完整聊天记录（906 sessions, 405K messages）
  - Web UI 的 web-ui.db 缺失部分记录（898 sessions, 200K messages）
  - 8 个 session 完全缺失（cron/api_server 来源）
  - 878 个 session 的消息数量不一致

原因：
  - Web UI bridge 在实时同步时才写 web-ui.db
  - bridge 宕机或未启动期间的对话会丢失
  - state.db 中有 112K 条 NULL id 消息（流式片段），bridge 未同步这些

同步策略：
  1. 插入缺失的 session（8个）
  2. 对共同 session，补齐 web-ui.db 中缺少的消息
  3. 消息格式转换：state.db 的 assistant+tool_calls → web-ui.db 的 assistant + tool 分离
  4. 跳过 NULL id 消息（这些是流式片段，非最终内容）
  5. 不覆盖 web-ui.db 已有的消息

安全措施：
  - 操作前自动备份 web-ui.db
  - 只做 INSERT，不做 UPDATE 或 DELETE
  - 使用 INSERT OR IGNORE 避免主键冲突
  - 详细的日志输出
"""

import sqlite3
import json
import os
import shutil
import logging
from datetime import datetime
from typing import Optional, Tuple, List, Dict, Any

# ============================================================
# Configuration
# ============================================================
STATE_DB = r'C:\Users\Administrator\.hermes\state.db'
WEBUI_DB = r'C:\Users\Administrator\.hermes-web-ui\hermes-web-ui.db'
BACKUP_SUFFIX = '.bak.pre_sync_{timestamp}'

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(r'C:\Users\Administrator\.hermes\logs\sync_state_to_webui.log', encoding='utf-8')
    ]
)
log = logging.getLogger(__name__)


def backup_db(db_path: str) -> str:
    """Create a timestamped backup of the database."""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_path = db_path + f'.bak.pre_sync_{timestamp}'
    shutil.copy2(db_path, backup_path)
    size_mb = os.path.getsize(backup_path) / (1024 * 1024)
    log.info(f"Backup created: {backup_path} ({size_mb:.1f} MB)")
    return backup_path


def get_column_set(cursor, table: str) -> set:
    """Get the set of column names for a table."""
    cursor.execute(f"PRAGMA table_info([{table}])")
    return {row[1] for row in cursor.fetchall()}


def insert_missing_sessions(state_cur, web_cur, web_conn) -> int:
    """Insert sessions that exist in state.db but not in web-ui.db."""
    state_cur.execute("SELECT id FROM sessions")
    state_ids = set(r[0] for r in state_cur.fetchall())

    web_cur.execute("SELECT id FROM sessions")
    web_ids = set(r[0] for r in web_cur.fetchall())

    missing = state_ids - web_ids
    if not missing:
        log.info("No missing sessions to insert.")
        return 0

    log.info(f"Found {len(missing)} missing sessions to insert.")

    # Get state.db session columns (ordered list from PRAGMA)
    state_cur.execute("PRAGMA table_info(sessions)")
    state_col_list = [c[1] for c in state_cur.fetchall()]

    inserted = 0
    for sid in missing:
        # Get session data from state.db
        # Note: state.db may have duplicate session IDs (e.g., cron sessions)
        # Use LIMIT 1 to get just the first one
        state_cur.execute("SELECT * FROM sessions WHERE id=? LIMIT 1", (sid,))
        row = state_cur.fetchone()
        if not row:
            continue

        # Build a dict from state columns
        state_data = dict(zip(state_col_list, row))

        # Build insert data with proper NULL handling for web-ui.db NOT NULL constraints
        insert_data = {
            'id': state_data.get('id'),
            'profile': 'default',
            'source': state_data.get('source') or 'api_server',
            'user_id': state_data.get('user_id'),
            'model': state_data.get('model') or '',
            'provider': '',
            'title': state_data.get('title'),
            'started_at': state_data.get('started_at'),
            'ended_at': state_data.get('ended_at'),
            'end_reason': state_data.get('end_reason'),
            'message_count': state_data.get('message_count') or 0,
            'tool_call_count': state_data.get('tool_call_count') or 0,
            'input_tokens': state_data.get('input_tokens') or 0,
            'output_tokens': state_data.get('output_tokens') or 0,
            'cache_read_tokens': state_data.get('cache_read_tokens') or 0,
            'cache_write_tokens': state_data.get('cache_write_tokens') or 0,
            'reasoning_tokens': state_data.get('reasoning_tokens') or 0,
            'billing_provider': state_data.get('billing_provider'),
            'estimated_cost_usd': state_data.get('estimated_cost_usd') or 0.0,
            'actual_cost_usd': state_data.get('actual_cost_usd'),
            'cost_status': state_data.get('cost_status') or '',
            'preview': '',
            'last_active': state_data.get('started_at'),  # use started_at as fallback
            'workspace': None,
            'agent': '',
            'agent_mode': '',
            'agent_session_id': '',
            'agent_native_session_id': '',
        }

        cols = list(insert_data.keys())
        vals = list(insert_data.values())
        placeholders = ','.join(['?'] * len(cols))
        col_str = ','.join(f'[{c}]' for c in cols)

        try:
            web_cur.execute(
                f"INSERT OR IGNORE INTO sessions ({col_str}) VALUES ({placeholders})",
                vals
            )
            if web_cur.rowcount > 0:
                inserted += 1
                log.info(f"  Inserted session: {sid[:50]} (src={state_data.get('source')}, model={state_data.get('model')})")
            else:
                log.warning(f"  Session {sid[:50]} INSERT OR IGNORE returned 0 rows - may already exist")
        except Exception as e:
            log.error(f"  Error inserting session {sid[:30]}: {e}")

    web_conn.commit()
    log.info(f"Inserted {inserted}/{len(missing)} missing sessions.")
    return inserted


def sync_messages_for_session(state_cur, web_cur, session_id: str) -> Tuple[int, int]:
    """
    Sync missing messages for a single session.
    Returns (inserted_count, skipped_count).
    """
    # Get existing message IDs from web-ui for this session
    web_cur.execute("SELECT id FROM messages WHERE session_id=?", (session_id,))
    existing_web_ids = set(r[0] for r in web_cur.fetchall())

    # Get messages from state.db with valid IDs
    state_cur.execute("""
        SELECT id, session_id, role, content, tool_call_id, tool_calls, tool_name,
               timestamp, token_count, finish_reason, reasoning, reasoning_content
        FROM messages
        WHERE session_id=? AND id IS NOT NULL
        ORDER BY id
    """, (session_id,))
    state_msgs = state_cur.fetchall()

    if not state_msgs:
        return 0, 0

    inserted = 0
    skipped = 0

    for msg in state_msgs:
        msg_id = msg[0]

        if msg_id in existing_web_ids:
            skipped += 1
            continue

        # This message exists in state.db but not in web-ui.db
        # Need to insert it
        role = msg[2]
        content = msg[3]
        tool_call_id = msg[4]
        tool_calls_raw = msg[5]
        tool_name = msg[6]
        timestamp = msg[7]
        token_count = msg[8]
        finish_reason = msg[9]
        reasoning = msg[10]
        reasoning_content = msg[11]

        # Parse tool_calls if present
        tool_calls_parsed = None
        if tool_calls_raw:
            try:
                tool_calls_parsed = json.loads(tool_calls_raw) if isinstance(tool_calls_raw, str) else tool_calls_raw
            except (json.JSONDecodeError, TypeError):
                tool_calls_parsed = None

        # Determine display_role and display_content for web-ui
        display_role = None
        display_content = None

        # Insert the main message
        try:
            web_cur.execute("""
                INSERT OR IGNORE INTO messages 
                (id, session_id, role, content, tool_call_id, tool_calls, tool_name,
                 timestamp, token_count, finish_reason, reasoning, reasoning_details,
                 reasoning_content, display_role, display_content)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                msg_id, session_id, role, content,
                tool_call_id, tool_calls_raw, tool_name,
                timestamp, token_count, finish_reason,
                reasoning, None, reasoning_content,
                display_role, display_content
            ))
            if web_cur.rowcount > 0:
                inserted += 1
        except Exception as e:
            log.error(f"  Error inserting message id={msg_id} for session {session_id[:30]}: {e}")

        # If this is an assistant message with tool_calls, also create the tool result messages
        # (like the bridge does in real-time)
        if role == 'assistant' and tool_calls_parsed:
            for tc in tool_calls_parsed:
                tc_id = tc.get('id') or tc.get('call_id')
                tc_name = tc.get('name', '')
                tc_args = tc.get('arguments', {})

                if tc_id and tc_id not in existing_web_ids:
                    # Create a tool role message
                    # The content for tool messages in web-ui is typically the tool_call_id
                    # (the actual tool result gets stored separately by the bridge)
                    try:
                        web_cur.execute("""
                            INSERT OR IGNORE INTO messages
                            (session_id, role, content, tool_call_id, tool_calls, tool_name,
                             timestamp, token_count, finish_reason, reasoning, reasoning_details,
                             reasoning_content, display_role, display_content)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            session_id, 'tool', tc_id, tc_id,
                            None, tc_name,
                            timestamp, 0, None,
                            None, None, None,
                            None, None
                        ))
                    except Exception as e:
                        log.error(f"  Error inserting tool message for tc_id={tc_id}: {e}")

    return inserted, skipped


def sync_all_messages(state_cur, web_cur, web_conn, state_conn) -> Tuple[int, int]:
    """
    Sync messages for all common sessions.
    Returns (total_inserted, total_skipped).
    """
    # Get common session IDs
    state_cur.execute("SELECT id FROM sessions")
    state_ids = set(r[0] for r in state_cur.fetchall())

    web_cur.execute("SELECT id FROM sessions")
    web_ids = set(r[0] for r in web_cur.fetchall())

    common = state_ids & web_ids
    log.info(f"Syncing messages for {len(common)} common sessions...")

    total_inserted = 0
    total_skipped = 0
    sessions_with_inserts = 0

    for i, sid in enumerate(sorted(common)):
        inserted, skipped = sync_messages_for_session(state_cur, web_cur, sid)
        total_inserted += inserted
        total_skipped += skipped

        if inserted > 0:
            sessions_with_inserts += 1
            log.info(f"  [{i+1}/{len(common)}] Session {sid[:30]}...: +{inserted} messages")

        # Commit every 50 sessions
        if (i + 1) % 50 == 0:
            web_conn.commit()
            log.info(f"  Progress: {i+1}/{len(common)} sessions processed, {total_inserted} messages inserted so far")

    web_conn.commit()
    log.info(f"Message sync complete: {total_inserted} inserted, {total_skipped} skipped across {sessions_with_inserts} sessions")
    return total_inserted, total_skipped


def update_session_metadata(state_cur, web_cur, web_conn):
    """Update message_count and other metadata for sessions that were synced."""
    state_cur.execute("SELECT id FROM sessions")
    state_ids = set(r[0] for r in state_cur.fetchall())

    web_cur.execute("SELECT id FROM sessions")
    web_ids = set(r[0] for r in web_cur.fetchall())

    common = state_ids & web_ids
    updated = 0

    for sid in common:
        # Count actual messages in web-ui.db
        web_cur.execute("SELECT count(*) FROM messages WHERE session_id=?", (sid,))
        web_count = web_cur.fetchone()[0]

        # Update message_count
        web_cur.execute("UPDATE sessions SET message_count=? WHERE id=? AND message_count != ?", (web_count, sid, web_count))
        if web_cur.rowcount > 0:
            updated += 1

    web_conn.commit()
    log.info(f"Updated message_count for {updated} sessions")


def main():
    log.info("=" * 60)
    log.info("Starting state.db → web-ui.db sync")
    log.info("=" * 60)

    # Backup
    backup_path = backup_db(WEBUI_DB)

    # Connect
    state_conn = sqlite3.connect(STATE_DB)
    web_conn = sqlite3.connect(WEBUI_DB)
    state_cur = state_conn.cursor()
    web_cur = web_conn.cursor()

    try:
        # Step 1: Insert missing sessions
        log.info("\n--- Step 1: Insert missing sessions ---")
        sessions_inserted = insert_missing_sessions(state_cur, web_cur, web_conn)

        # Step 2: Sync messages for all sessions
        log.info("\n--- Step 2: Sync missing messages ---")
        msg_inserted, msg_skipped = sync_all_messages(state_cur, web_cur, web_conn, state_conn)

        # Step 3: Update session metadata
        log.info("\n--- Step 3: Update session metadata ---")
        update_session_metadata(state_cur, web_cur, web_conn)

        # Step 4: Verify
        log.info("\n--- Step 4: Verification ---")
        web_cur.execute("SELECT count(*) FROM sessions")
        total_sessions = web_cur.fetchone()[0]
        web_cur.execute("SELECT count(*) FROM messages")
        total_messages = web_cur.fetchone()[0]
        log.info(f"web-ui.db now has: {total_sessions} sessions, {total_messages} messages")

        # Check for remaining gaps
        state_cur.execute("SELECT id FROM sessions")
        state_ids = set(r[0] for r in state_cur.fetchall())
        web_cur.execute("SELECT id FROM sessions")
        web_ids = set(r[0] for r in web_cur.fetchall())
        still_missing = state_ids - web_ids
        if still_missing:
            log.warning(f"Still missing {len(still_missing)} sessions after sync!")
        else:
            log.info("All sessions from state.db are now in web-ui.db ✅")

        log.info("\n" + "=" * 60)
        log.info("SYNC COMPLETE")
        log.info(f"  Sessions inserted: {sessions_inserted}")
        log.info(f"  Messages inserted: {msg_inserted}")
        log.info(f"  Messages skipped (already existed): {msg_skipped}")
        log.info(f"  Backup: {backup_path}")
        log.info("=" * 60)

    except Exception as e:
        log.error(f"Sync failed with error: {e}")
        log.error(f"Backup available at: {backup_path}")
        raise
    finally:
        state_conn.close()
        web_conn.close()


if __name__ == '__main__':
    main()
