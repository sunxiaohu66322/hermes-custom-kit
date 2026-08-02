#!/usr/bin/env python3
"""Verify and import April sessions from 101 export into 103 WebUI DB"""

import sqlite3
import json
import sys
from datetime import datetime

EXPORT_FILE = 'I:/.hermes/scripts/april_sessions_export.json'
NEW_DB = 'I:/.hermes/webui/hermes-web-ui.db'

def main():
    # Load export
    with open(EXPORT_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    sessions = data['sessions']
    messages = data['messages']
    
    print(f'Export contains: {len(sessions)} sessions, {sum(len(v) for v in messages.values())} messages')
    
    for s in sessions[:5]:
        started = s.get('started_at', 'N/A')
        if started and started != 'N/A' and isinstance(started, (int, float)):
            started = datetime.fromtimestamp(started)
        print(f'  {s["id"][:25]} | started={started} | {s.get("title", "N/A")[:50]}')

    # Connect to new DB
    new_conn = sqlite3.connect(NEW_DB)
    new_cur = new_conn.cursor()

    # Check existing IDs
    new_cur.execute('SELECT id FROM sessions')
    existing_ids = set(r[0] for r in new_cur.fetchall())
    print(f'\nExisting sessions in new DB: {len(existing_ids)}')

    # Insert sessions
    inserted = 0
    skipped = 0
    migrated_ids = []

    for s in sessions:
        sid = s['id']
        if sid in existing_ids:
            skipped += 1
            continue

        try:
            new_cur.execute('''
                INSERT INTO sessions (id, profile, source, user_id, model, provider, title, 
                    started_at, ended_at, end_reason, message_count, tool_call_count, 
                    input_tokens, output_tokens, cache_read_tokens, cache_write_tokens, 
                    reasoning_tokens, billing_provider, estimated_cost_usd, actual_cost_usd, 
                    cost_status, preview, last_active, workspace, agent, agent_mode, 
                    agent_session_id, agent_native_session_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                sid,
                s.get('profile', 'default'),
                s.get('source', 'api_server'),
                s.get('user_id'),
                s.get('model', ''),
                s.get('provider', ''),
                s.get('title'),
                s.get('started_at'),
                s.get('ended_at'),
                s.get('end_reason'),
                s.get('message_count', 0),
                s.get('tool_call_count', 0),
                s.get('input_tokens', 0),
                s.get('output_tokens', 0),
                s.get('cache_read_tokens', 0),
                s.get('cache_write_tokens', 0),
                s.get('reasoning_tokens', 0),
                s.get('billing_provider'),
                s.get('estimated_cost_usd', 0),
                s.get('actual_cost_usd'),
                s.get('cost_status', ''),
                s.get('preview', ''),
                s.get('last_active'),
                s.get('workspace'),
                s.get('agent', ''),
                s.get('agent_mode', ''),
                s.get('agent_session_id', ''),
                s.get('agent_native_session_id', ''),
            ))
            inserted += 1
            migrated_ids.append(sid)
        except Exception as e:
            print(f'  ERROR inserting session {sid[:20]}...: {e}')

    print(f'Sessions: {inserted} inserted, {skipped} skipped')

    # Insert messages
    total_msgs = 0
    for sid in migrated_ids:
        if sid not in messages:
            continue
        for m in messages[sid]:
            try:
                new_cur.execute('''
                    INSERT INTO messages (session_id, role, content, tool_call_id, tool_calls, 
                        tool_name, timestamp, token_count, finish_reason, reasoning, 
                        reasoning_details, reasoning_content, display_role, display_content)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    m['session_id'],
                    m['role'],
                    m['content'],
                    m.get('tool_call_id'),
                    m.get('tool_calls'),
                    m.get('tool_name'),
                    m['timestamp'],
                    m.get('token_count'),
                    m.get('finish_reason'),
                    m.get('reasoning'),
                    m.get('reasoning_details'),
                    m.get('reasoning_content'),
                    m.get('display_role'),
                    m.get('display_content'),
                ))
                total_msgs += 1
            except Exception as e:
                print(f'  ERROR inserting message: {e}')

        msg_count = len(messages[sid])
        if msg_count > 0:
            print(f'  Session {sid[:25]}...: {msg_count} messages')

    print(f'Total messages migrated: {total_msgs}')

    # Commit
    new_conn.commit()

    # Verify
    new_cur.execute('SELECT count(*) FROM sessions')
    total_sessions = new_cur.fetchone()[0]
    new_cur.execute('SELECT count(*) FROM messages')
    total_messages = new_cur.fetchone()[0]
    
    may1 = datetime(2026,5,1).timestamp()
    new_cur.execute('SELECT count(*) FROM sessions WHERE started_at < ?', (may1,))
    april_count = new_cur.fetchone()[0]
    
    print(f'\n=== RESULT ===')
    print(f'Total sessions: {total_sessions} (was {len(existing_ids)})')
    print(f'Total messages: {total_messages}')
    print(f'April sessions (before May 1): {april_count}')
    print(f'Migration complete!')

    new_conn.close()


if __name__ == '__main__':
    main()
