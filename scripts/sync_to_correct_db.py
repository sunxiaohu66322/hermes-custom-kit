#!/usr/bin/env python3
"""
Sync missing sessions and messages from state.db to the CORRECT web-ui.db
at I:/.hermes/webui/hermes-web-ui.db (not C:/Users/Administrator/.hermes-web-ui/)

Root cause of display issue: the Web UI server uses I:/.hermes/webui/ as dataDir,
not C:/Users/Administrator/.hermes-web-ui/. Previous sync went to the wrong DB.
"""

import sqlite3
import datetime
import os
import sys

STATE_DB = 'C:/Users/Administrator/.hermes/state.db'
CORRECT_WEBUI_DB = 'I:/.hermes/webui/hermes-web-ui.db'
WRONG_WEBUI_DB = 'C:/Users/Administrator/.hermes-web-ui/hermes-web-ui.db'

# Columns that exist in webui.db sessions table (ordered)
WEBUI_SESSION_COLS = [
    'id', 'profile', 'source', 'user_id', 'model', 'provider', 'title',
    'started_at', 'ended_at', 'end_reason', 'message_count', 'tool_call_count',
    'input_tokens', 'output_tokens', 'cache_read_tokens', 'cache_write_tokens',
    'reasoning_tokens', 'billing_provider', 'estimated_cost_usd', 'actual_cost_usd',
    'cost_status', 'preview', 'last_active', 'workspace', 'agent', 'agent_mode',
    'agent_session_id', 'agent_native_session_id'
]

# NOT NULL columns in webui.db with their defaults
NOTNULL_DEFAULTS = {
    'profile': 'default',
    'source': 'api_server',
    'model': '',
    'provider': '',
    'message_count': 0,
    'tool_call_count': 0,
    'input_tokens': 0,
    'output_tokens': 0,
    'cache_read_tokens': 0,
    'cache_write_tokens': 0,
    'reasoning_tokens': 0,
    'estimated_cost_usd': 0.0,
    'cost_status': '',
    'preview': '',
    'last_active': 0,
    'agent': '',
    'agent_mode': '',
    'agent_session_id': '',
    'agent_native_session_id': '',
}

# Columns shared between state.db and webui.db
SHARED_COLS = [c for c in WEBUI_SESSION_COLS if c in [
    'id', 'source', 'user_id', 'model', 'title', 'started_at', 'ended_at',
    'end_reason', 'message_count', 'tool_call_count', 'input_tokens',
    'output_tokens', 'cache_read_tokens', 'cache_write_tokens', 'reasoning_tokens',
    'billing_provider', 'estimated_cost_usd', 'actual_cost_usd', 'cost_status'
]]


def backup_db(db_path):
    """Create a backup of the database before modifying it."""
    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_path = db_path.replace('.db', f'.bak.pre_correct_sync_{timestamp}')
    import shutil
    shutil.copy2(db_path, backup_path)
    print(f"Backup created: {backup_path} ({os.path.getsize(backup_path)/1024:.0f} KB)")
    return backup_path


def sync_sessions(state_conn, webui_conn):
    """Sync missing sessions from state.db to webui.db"""
    cs = state_conn.cursor()
    cw = webui_conn.cursor()

    # Get existing session IDs in webui.db
    cw.execute('SELECT id FROM sessions')
    webui_ids = set(row[0] for row in cw.fetchall())
    print(f"Existing sessions in webui.db: {len(webui_ids)}")

    # Get all sessions from state.db
    cs.execute('SELECT * FROM sessions')
    state_cols = [desc[0] for desc in cs.description]
    state_rows = cs.fetchall()
    print(f"Total sessions in state.db: {len(state_rows)}")

    # Find missing sessions
    missing = []
    for row in state_rows:
        d = dict(zip(state_cols, row))
        if d['id'] not in webui_ids:
            missing.append(d)
    print(f"Missing sessions to sync: {len(missing)}")

    if not missing:
        print("No missing sessions to sync.")
        return 0

    # Insert missing sessions
    inserted = 0
    for d in missing:
        insert_data = {}
        for col in WEBUI_SESSION_COLS:
            if col in SHARED_COLS:
                val = d.get(col)
                # Handle NOT NULL columns with NULL values
                if val is None and col in NOTNULL_DEFAULTS:
                    val = NOTNULL_DEFAULTS[col]
                insert_data[col] = val
            elif col in NOTNULL_DEFAULTS:
                insert_data[col] = NOTNULL_DEFAULTS[col]
            else:
                insert_data[col] = None

        # Set profile
        insert_data['profile'] = 'default'

        # Set last_active = COALESCE(ended_at, started_at) if not set
        if not insert_data.get('last_active'):
            insert_data['last_active'] = insert_data.get('ended_at') or insert_data.get('started_at') or 0

        # Generate preview from first user message
        cs.execute('''
            SELECT SUBSTR(content, 1, 63) FROM messages 
            WHERE session_id = ? AND role = 'user' AND content IS NOT NULL
            ORDER BY timestamp, id LIMIT 1
        ''', (d['id'],))
        preview_row = cs.fetchone()
        if preview_row and preview_row[0]:
            insert_data['preview'] = preview_row[0].replace('\n', ' ').replace('\r', ' ')

        # Build INSERT statement
        cols = list(insert_data.keys())
        placeholders = ','.join(['?'] * len(cols))
        col_names = ','.join(cols)
        values = [insert_data[c] for c in cols]

        try:
            cw.execute(f'INSERT OR IGNORE INTO sessions ({col_names}) VALUES ({placeholders})', values)
            if cw.rowcount > 0:
                inserted += 1
        except Exception as e:
            print(f"  Error inserting session {d['id']}: {e}")

    webui_conn.commit()
    print(f"Successfully inserted {inserted} sessions")
    return inserted


def sync_messages(state_conn, webui_conn):
    """Sync missing messages from state.db to webui.db"""
    cs = state_conn.cursor()
    cw = webui_conn.cursor()

    # Get existing message IDs in webui.db
    cw.execute('SELECT MAX(id) FROM messages')
    max_id = cw.fetchone()[0] or 0
    print(f"Max message ID in webui.db: {max_id}")

    # Get session IDs that exist in webui.db
    cw.execute('SELECT id FROM sessions')
    webui_session_ids = set(row[0] for row in cw.fetchall())

    # Get webui messages table structure
    cw.execute('PRAGMA table_info(messages)')
    webui_msg_cols = [col[1] for col in cw.fetchall()]
    print(f"WebUI messages columns: {webui_msg_cols}")

    # Get state messages table structure
    cs.execute('PRAGMA table_info(messages)')
    state_msg_cols = [col[1] for col in cs.fetchall()]
    print(f"State messages columns: {state_msg_cols}")

    # Shared message columns
    shared_msg_cols = [c for c in webui_msg_cols if c in state_msg_cols]
    print(f"Shared message columns: {shared_msg_cols}")

    # For each session in webui.db, check if messages need syncing
    # Use content-based matching to avoid ID conflicts
    total_inserted = 0
    next_id = max_id + 1

    for sid in webui_session_ids:
        # Get existing messages in webui.db for this session (for matching)
        cw.execute('SELECT role, timestamp, SUBSTR(content, 1, 200) FROM messages WHERE session_id = ? ORDER BY timestamp, id', (sid,))
        existing_msgs = set((row[0], row[1], row[2] or '') for row in cw.fetchall())

        # Get messages from state.db for this session
        cs.execute(f'SELECT {",".join(shared_msg_cols)} FROM messages WHERE session_id = ? AND id IS NOT NULL ORDER BY timestamp, id', (sid,))
        state_msgs = cs.fetchall()

        new_msgs = []
        for row in state_msgs:
            d = dict(zip(shared_msg_cols, row))
            # Content-based matching
            key = (d.get('role'), d.get('timestamp'), (d.get('content') or '')[:200])
            if key not in existing_msgs:
                new_msgs.append(d)

        if new_msgs:
            for d in new_msgs:
                d['id'] = next_id
                next_id += 1
                # Set display_role and display_content if columns exist
                if 'display_role' in webui_msg_cols and 'display_role' not in d:
                    d['display_role'] = d.get('role')
                if 'display_content' in webui_msg_cols and 'display_content' not in d:
                    d['display_content'] = d.get('content')

            # Insert new messages
            insert_cols = [c for c in webui_msg_cols if c in shared_msg_cols or c in ('display_role', 'display_content')]
            # Make sure 'id' is included
            if 'id' not in insert_cols:
                insert_cols.insert(0, 'id')

            for d in new_msgs:
                values = []
                for col in insert_cols:
                    val = d.get(col)
                    if val is None and col == 'tool_name':
                        val = ''
                    values.append(val)

                placeholders = ','.join(['?'] * len(insert_cols))
                col_names = ','.join(insert_cols)
                try:
                    cw.execute(f'INSERT INTO messages ({col_names}) VALUES ({placeholders})', values)
                    total_inserted += 1
                except Exception as e:
                    if 'UNIQUE constraint' not in str(e):
                        print(f"  Error inserting message for session {sid}: {e}")
                    next_id -= 1  # Reclaim the ID

            webui_conn.commit()

    print(f"Successfully inserted {total_inserted} messages")
    return total_inserted


def main():
    print("=" * 60)
    print("Sync state.db → I:\\.hermes\\webui\\hermes-web-ui.db")
    print("(CORRECT database path)")
    print("=" * 60)

    # Verify both DBs exist
    for db_path in [STATE_DB, CORRECT_WEBUI_DB]:
        if not os.path.exists(db_path):
            print(f"ERROR: Database not found: {db_path}")
            sys.exit(1)
        print(f"  {db_path}: {os.path.getsize(db_path)/1024:.0f} KB")

    # Backup the correct DB
    backup_db(CORRECT_WEBUI_DB)

    # Connect to both databases
    state_conn = sqlite3.connect(STATE_DB)
    webui_conn = sqlite3.connect(CORRECT_WEBUI_DB)

    try:
        # Sync sessions
        print("\n--- Syncing Sessions ---")
        sessions_inserted = sync_sessions(state_conn, webui_conn)

        # Sync messages
        print("\n--- Syncing Messages ---")
        messages_inserted = sync_messages(state_conn, webui_conn)

        # Update stats for all sessions
        print("\n--- Updating Session Stats ---")
        cw = webui_conn.cursor()
        cw.execute('''UPDATE sessions SET 
            message_count = COALESCE((SELECT COUNT(*) FROM messages WHERE session_id = sessions.id), 0),
            last_active = COALESCE((SELECT MAX(timestamp) FROM messages WHERE session_id = sessions.id), started_at)
            WHERE last_active IS NULL OR last_active = 0 OR last_active = started_at
        ''')
        print(f"Updated stats for {cw.rowcount} sessions")

        # Update preview for sessions with empty preview
        cw.execute("SELECT id FROM sessions WHERE preview IS NULL OR preview = ''")
        empty_preview_ids = [row[0] for row in cw.fetchall()]
        updated_preview = 0
        for sid in empty_preview_ids:
            cw.execute('''
                SELECT SUBSTR(REPLACE(REPLACE(content, CHAR(10), ' '), CHAR(13), ' '), 1, 63)
                FROM messages WHERE session_id = ? AND role = 'user' AND content IS NOT NULL
                ORDER BY timestamp, id LIMIT 1
            ''', (sid,))
            row = cw.fetchone()
            if row and row[0]:
                cw.execute('UPDATE sessions SET preview = ? WHERE id = ?', (row[0], sid))
                updated_preview += 1
        webui_conn.commit()
        print(f"Updated preview for {updated_preview} sessions")

        # Final stats
        cw.execute('SELECT COUNT(*) FROM sessions')
        total_sessions = cw.fetchone()[0]
        cw.execute('SELECT COUNT(*) FROM messages')
        total_messages = cw.fetchone()[0]
        print(f"\n--- Final Stats ---")
        print(f"Total sessions: {total_sessions}")
        print(f"Total messages: {total_messages}")

        # Verify date distribution
        cw.execute('''SELECT strftime('%Y-%m-%d', last_active, 'unixepoch') as d, COUNT(*) FROM sessions 
        GROUP BY d ORDER BY d DESC LIMIT 15''')
        print("\n=== Sessions by date ===")
        for row in cw.fetchall():
            print(f"  {row[0]}: {row[1]} sessions")

    finally:
        state_conn.close()
        webui_conn.close()


if __name__ == '__main__':
    main()
