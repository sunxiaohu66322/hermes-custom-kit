import sqlite3, os
from datetime import datetime

dbs = [
    "/home/simon/.hermes/sessions.db",
    "/home/simon/.hermes/hermes.db",
    "/home/simon/.hermes/hermes-state.db",
    "/home/simon/.hermes/hermes_state.db",
    "/home/simon/.hermes/sessions/state.db",
    "/home/simon/.hermes/hermes-agent/gateway/sessions.db",
    "/home/simon/.hermes/webui/hermes-web-ui.db",
    "/home/simon/.hermes/state_backup.db",
]

for db_path in dbs:
    if not os.path.exists(db_path):
        print("SKIP (not found): %s" % db_path)
        continue
    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [r[0] for r in cur.fetchall()]
        session_tables = [t for t in tables if any(k in t.lower() for k in ["session","message","chat"])]
        if not session_tables:
            conn.close()
            continue
        print("=== %s ===" % db_path)
        print("  tables: %s" % session_tables)
        for t in session_tables:
            try:
                cur.execute("SELECT count(*) FROM [%s]" % t)
                cnt = cur.fetchone()[0]
                cur.execute("PRAGMA table_info([%s])" % t)
                cols = [r[1] for r in cur.fetchall()]
                date_cols = [c for c in cols if any(k in c.lower() for k in ["date","time","at","stamp","created"])]
                info = "rows=%d" % cnt
                for dc in date_cols:
                    try:
                        cur.execute("SELECT min([%s]), max([%s]) FROM [%s] WHERE [%s] > 0" % (dc,dc,t,dc))
                        r = cur.fetchone()
                        if r and r[0]:
                            mn = datetime.fromtimestamp(r[0]).strftime("%Y-%m-%d")
                            mx = datetime.fromtimestamp(r[1]).strftime("%Y-%m-%d")
                            info += ", %s=%s~%s" % (dc,mn,mx)
                    except: pass
                print("  %s: %s" % (t, info))
            except Exception as e:
                print("  %s: err %s" % (t, e))
        conn.close()
    except Exception as e:
        print("=== %s === err: %s" % (db_path, e))
