#!/usr/bin/env python3
"""Migrate April sessions from 101 old WebUI DB to 103 current WebUI DB"""

import sqlite3
import sys
from datetime import datetime

OLD_DB = '/tmp/old-webui.db'
NEW_DB = 'I:/.hermes/webui/hermes-web-ui.db'

def main():
    # Check old DB
    try:
        old_conn = sqlite3.connect(OLD_DB)
        old_cur = old_conn.cursor()
        old_cur.execute('PRAGMA integrity_check')
        integrity = old_cur.fetchone()
        print(f'Old DB integrity: {integrity}')
        old_cur.execute('SELECT name FROM sqlite_master WHERE type="table"')
        tables = old_cur.fetchall()
        print(f'Old DB tables: {tables}')
    except Exception as e:
        print(f'Old DB error: {e}')
        sys.exit(1)

    # Check new DB
    try:
        new_conn = sqlite3.connect(NEW_DB)
        new_cur = new_conn.cursor()
        new_cur.execute('PRAGMA integrity_check')
        integrity = new_cur.fetchone()
        print(f'New DB integrity: {integrity}')
    except Exception as e:
        print(f'New DB error: {e}')
        sys.exit(1)

    may1 = datetime(2026,5,1).timestamp()

    # Get April sessions (started_at < May 1, or UUID-format IDs with NULL started_at)
    old_cur.execute('''
        SELECT id, profile, source, user_id, model, title, started_at, ended_at, 
               end_reason, message_count, tool_call_count, input_tokens, output_tokens,
               cache_read_tokens, cache_write_tokens, reasoning_tokens, billing_provider,
               estimated_cost_usd, actual_cost_usd, cost_status, preview, last_active, 
               workspace, provider, agent, agent_mode, agent_session_id, agent_native_session_id
        FROM sessions 
        WHERE (started_at IS NOT NULL AND started_at < ?) 
           OR (started_at IS NULL AND id NOT LIKE 'mq%' AND id NOT LIKE 'cron_%' AND id NOT LIKE 'api-%' AND id NOT LIKE '2026%')
        ORDER BY started_at ASC
    ''', (may1,))

    sessions = old_cur.fetchall()
    print(f'Found {len(sessions)} sessions to migrate')

    # Check existing IDs
    new_cur.execute('SELECT id FROM sessions')
    existing_ids = set(r[0] for r in new_cur.fetchall())

    # Insert sessions
    inserted_sessions = 0
    skipped_sessions = 0
    migrated_session_ids = []

    for s in sessions:
        sid = s[0]
        if sid in existing_ids:
            print(f'  SKIP session {sid[:20]}... (already exists)')
            skipped_sessions += 1
            continue

        sid, profile, source, user_id, model, title, started_at, ended_at, \
            end_reason, message_count, tool_call_count, input_tokens, output_tokens, \
            cache_read_tokens, cache_write_tokens, reasoning_tokens, billing_provider, \
            estimated_cost_usd, actual_cost_usd, cost_status, preview, last_active, \
            workspace, provider, agent, agent_mode, agent_session_id, agent_native_session_id = s

        try:
            new_cur.execute('''
                INSERT INTO sessions (id, profile, source, user_id, model, provider, title, 
                    started_at, ended_at, end_reason, message_count, tool_call_count, 
                    input_tokens, output_tokens, cache_read_tokens, cache_write_tokens, 
                    reasoning_tokens, billing_provider, estimated_cost_usd, actual_cost_usd, 
                    cost_status, preview, last_active, workspace, agent, agent_mode, 
                    agent_session_id, agent_native_session_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (sid, profile, source, user_id, model, provider, title, 
                  started_at, ended_at, end_reason, message_count, tool_call_count, 
                  input_tokens, output_tokens, cache_read_tokens, cache_write_tokens, 
                  reasoning_tokens, billing_provider, estimated_cost_usd, actual_cost_usd, 
                  cost_status, preview, last_active, workspace, agent, agent_mode, 
                  agent_session_id, agent_native_session_id))
            inserted_sessions += 1
            migrated_session_ids.append(sid)
        except Exception as e:
            print(f'  ERROR inserting session {sid[:20]}...: {e}')

    print(f'Inserted {inserted_sessions} sessions, skipped {skipped_sessions}')

    # Migrate messages
    print(f'Migrating messages for {len(migrated_session_ids)} sessions...')
    total_msgs = 0

    for sid in migrated_session_ids:
        old_cur.execute('''
            SELECT id, session_id, role, content, tool_call_id, tool_calls, tool_name,
                   timestamp, token_count, finish_reason, reasoning, reasoning_details,
                   reasoning_content, codex_reasoning_items, display_role, display_content
            FROM messages WHERE session_id = ?
        ''', (sid,))
        msgs = old_cur.fetchall()

        for m in msgs:
            msg_id, session_id, role, content, tool_call_id, tool_calls, tool_name, \
                timestamp, token_count, finish_reason, reasoning, reasoning_details, \
                reasoning_content, codex_reasoning_items, display_role, display_content = m

            try:
                new_cur.execute('''
                    INSERT INTO messages (session_id, role, content, tool_call_id, tool_calls, 
                        tool_name, timestamp, token_count, finish_reason, reasoning, 
                        reasoning_details, reasoning_content, display_role, display_content)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (session_id, role, content, tool_call_id, tool_calls, 
                      tool_name, timestamp, token_count, finish_reason, reasoning, 
                      reasoning_details, reasoning_content, display_role, display_content))
                total_msgs += 1
            except Exception as e:
                print(f'  ERROR inserting message for {sid[:20]}...: {e}')

        if len(msgs) > 0:
            print(f'  Session {sid[:20]}...: {len(msgs)} messages')

    print(f'Total messages migrated: {total_msgs}')

    # Commit
    new_conn.commit()

    # Verify
    new_cur.execute('SELECT count(*) FROM sessions')
    total_sessions = new_cur.fetchone()[0]
    new_cur.execute('SELECT count(*) FROM messages')
    total_messages = new_cur.fetchone()[0]
    print(f'\nFinal: {total_sessions} sessions, {total_messages} messages in new DB')

    # Check April sessions
    new_cur.execute('SELECT count(*) FROM sessions WHERE started_at < ?', (may1,))
    april_count = new_cur.fetchone()[0]
    print(f'April sessions in new DB: {april_count}')

    old_conn.close()
    new_conn.close()
    print('\nMigration complete!')

if __name__ == '__main__':
    main()
