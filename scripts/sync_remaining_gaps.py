#!/usr/bin/env python3
"""
sync_remaining_gaps.py — 补齐剩余的消息缺口
针对 sync_state_to_webui.py 首次运行后仍缺失的消息

关键发现：state.db 和 web-ui.db 的消息 ID 空间不同。
同一个 ID 在两个数据库中可能属于不同 session。
所以对于缺失消息，需要分配新的 ID（从 web-ui.db max_id + 1 开始）。
"""

import sqlite3
import json
import os
import shutil
import logging
from datetime import datetime

STATE_DB = r'C:\Users\Administrator\.hermes\state.db'
WEBUI_DB = r'C:\Users\Administrator\.hermes-web-ui\hermes-web-ui.db'

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(r'C:\Users\Administrator\.hermes\logs\sync_remaining_gaps.log', encoding='utf-8')
    ]
)
log = logging.getLogger(__name__)


def main():
    log.info("=" * 60)
    log.info("Syncing remaining message gaps (with new ID allocation)")
    log.info("=" * 60)

    # Backup
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_path = WEBUI_DB + f'.bak.pre_gap_sync_{timestamp}'
    shutil.copy2(WEBUI_DB, backup_path)
    log.info(f"Backup: {backup_path}")

    state_conn = sqlite3.connect(STATE_DB)
    web_conn = sqlite3.connect(WEBUI_DB)
    state_cur = state_conn.cursor()
    web_cur = web_conn.cursor()

    # Get current max ID in web-ui.db
    web_cur.execute("SELECT max(id) FROM messages")
    next_id = (web_cur.fetchone()[0] or 0) + 1
    log.info(f"Starting new ID allocation from: {next_id}")

    # Find all sessions with message gaps
    state_cur.execute("SELECT id FROM sessions")
    all_sids = [r[0] for r in state_cur.fetchall()]

    total_inserted = 0
    sessions_fixed = 0

    for sid in all_sids:
        # Get web-ui message IDs for this session
        web_cur.execute("SELECT id FROM messages WHERE session_id=?", (sid,))
        web_msg_ids = set(r[0] for r in web_cur.fetchall())

        # Get state.db messages with valid IDs that are NOT in web-ui for this session
        state_cur.execute("""
            SELECT id, session_id, role, content, tool_call_id, tool_calls, tool_name,
                   timestamp, token_count, finish_reason, reasoning, reasoning_content
            FROM messages
            WHERE session_id=? AND id IS NOT NULL
            ORDER BY id
        """, (sid,))

        state_msgs = state_cur.fetchall()
        if not state_msgs:
            continue

        # Find which state messages are missing from web-ui (for this specific session)
        # We compare by (session_id, role, timestamp, content_prefix) since IDs differ
        # But more simply: check how many messages web-ui has vs state.db
        # If web has fewer, we need to insert the missing ones

        # Actually, we need to identify which specific messages are missing.
        # Since IDs don't match across DBs, we use content-based matching.
        
        # Get web-ui messages for this session with content
        web_cur.execute("""
            SELECT role, timestamp, substr(content, 1, 200)
            FROM messages WHERE session_id=?
        """, (sid,))
        web_content_set = set(web_cur.fetchall())

        # Find state messages not in web-ui by content
        missing_for_session = []
        for msg in state_msgs:
            msg_id, session_id, role, content, tool_call_id, tool_calls, tool_name, \
                timestamp, token_count, finish_reason, reasoning, reasoning_content = msg
            
            # Check if this message already exists in web-ui by content match
            content_key = (role, timestamp, (content or '')[:200])
            if content_key not in web_content_set:
                missing_for_session.append(msg)

        if not missing_for_session:
            continue

        sessions_fixed += 1
        session_inserted = 0

        for msg in missing_for_session:
            msg_id, session_id, role, content, tool_call_id, tool_calls, tool_name, \
                timestamp, token_count, finish_reason, reasoning, reasoning_content = msg

            try:
                # Allocate new ID
                new_id = next_id
                next_id += 1

                web_cur.execute("""
                    INSERT INTO messages
                    (id, session_id, role, content, tool_call_id, tool_calls, tool_name,
                     timestamp, token_count, finish_reason, reasoning, reasoning_details,
                     reasoning_content, display_role, display_content)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    new_id, session_id, role, content,
                    tool_call_id, tool_calls, tool_name,
                    timestamp, token_count or 0, finish_reason,
                    reasoning, None, reasoning_content,
                    None, None
                ))
                session_inserted += 1
                total_inserted += 1
            except Exception as e:
                log.error(f"Error inserting msg new_id={new_id} (orig_id={msg_id}) for session {sid[:30]}: {e}")

        if session_inserted > 0:
            log.info(f"  Session {sid[:40]}...: +{session_inserted} messages")

        # Commit per session
        web_conn.commit()

    # Update message_count for affected sessions
    log.info("Updating session metadata...")
    state_cur.execute("SELECT id FROM sessions")
    for row in state_cur.fetchall():
        sid = row[0]
        web_cur.execute("SELECT count(*) FROM messages WHERE session_id=?", (sid,))
        count = web_cur.fetchone()[0]
        web_cur.execute("UPDATE sessions SET message_count=? WHERE id=? AND message_count != ?", (count, sid, count))
    web_conn.commit()

    # Final verification
    web_cur.execute("SELECT count(*) FROM sessions")
    total_sessions = web_cur.fetchone()[0]
    web_cur.execute("SELECT count(*) FROM messages")
    total_messages = web_cur.fetchone()[0]

    log.info(f"\n{'=' * 60}")
    log.info(f"GAP SYNC COMPLETE")
    log.info(f"  Sessions fixed: {sessions_fixed}")
    log.info(f"  Messages inserted: {total_inserted}")
    log.info(f"  web-ui.db now: {total_sessions} sessions, {total_messages} messages")
    log.info(f"{'=' * 60}")

    state_conn.close()
    web_conn.close()


if __name__ == '__main__':
    main()
