#!/usr/bin/env python3
"""Quick check of old WebUI DB"""
import sqlite3

# Try different ways to open
for path in ['/tmp/old-webui-101.db', '/tmp/old-webui.db']:
    for method in ['normal', 'uri_ro', 'uri_rw']:
        try:
            if method == 'normal':
                conn = sqlite3.connect(path)
            elif method == 'uri_ro':
                conn = sqlite3.connect(f'file:{path}?mode=ro', uri=True)
            else:
                conn = sqlite3.connect(f'file:{path}?mode=rw', uri=True)
            
            cur = conn.cursor()
            cur.execute('SELECT name FROM sqlite_master WHERE type="table"')
            tables = cur.fetchall()
            print(f'{path} ({method}): tables={tables}')
            if tables:
                cur.execute('SELECT count(*) FROM sessions')
                print(f'  sessions: {cur.fetchone()[0]}')
            conn.close()
        except Exception as e:
            print(f'{path} ({method}): ERROR - {e}')

# Also try with journal_mode check
try:
    conn = sqlite3.connect('/tmp/old-webui-101.db')
    cur = conn.cursor()
    # Check if it's actually a SQLite file
    with open('/tmp/old-webui-101.db', 'rb') as f:
        header = f.read(16)
        print(f'File header: {header}')
    conn.close()
except Exception as e:
    print(f'Header check error: {e}')
