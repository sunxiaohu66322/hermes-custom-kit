#!/usr/bin/env python3
"""List all codegraph instances under /home/simon with mtime/file_count."""
import os
import sqlite3
import subprocess
from pathlib import Path

result = subprocess.run(
    ["find", "/home/simon", "-maxdepth", "6", "-name", "codegraph.db", "-type", "f"],
    capture_output=True, text=True, timeout=30
)
dbs = sorted(result.stdout.strip().split("\n"))

print(f"{'mtime':<20} {'files':>6} {'nodes':>6} {'size':>10}  path")
print("-" * 100)
for db in dbs:
    if not db or not os.path.exists(db):
        continue
    st = os.stat(db)
    import datetime
    mtime = datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M")
    size_kb = st.st_size // 1024
    files_cnt = "-"
    nodes_cnt = "-"
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        cur = c.cursor()
        cur.execute("SELECT COUNT(*) FROM files")
        files_cnt = str(cur.fetchone()[0])
        cur.execute("SELECT COUNT(*) FROM nodes")
        nodes_cnt = str(cur.fetchone()[0])
        c.close()
    except Exception as e:
        files_cnt = f"ERR:{e.__class__.__name__}"
    print(f"{mtime:<20} {files_cnt:>6} {nodes_cnt:>6} {size_kb:>8}KB  {db}")
