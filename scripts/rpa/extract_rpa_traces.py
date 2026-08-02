#!/usr/bin/env python3
"""Extract RPA-related trajectories from Hermes state.db for SkillOpt-Sleep."""
import sqlite3, json, os, re, sys
from pathlib import Path

def extract_rpa_traces(db_path, output_dir):
    """Extract RPA-related conversation traces from Hermes state.db."""
    os.makedirs(output_dir, exist_ok=True)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # RPA-related keywords
    rpa_keywords = [
        "collect", "采集", "doudian", "抖店", "yingdao", "影刀",
        "rpa", "automat", "browser", "chrome", "cdp",
        "shop_01", "shop_02", "violation", "违规",
        "商品", "订单", "售后", "体验分"
    ]
    
    pattern = "|".join(rpa_keywords)
    
    # Get all messages
    try:
        cursor.execute("SELECT id, session_id, role, content FROM messages WHERE content LIKE '%' || '采集' || '%' OR content LIKE '%doudian%' OR content LIKE '%影刀%' OR content LIKE '%rpa%' OR content LIKE '%抖店%' LIMIT 500")
    except:
        # Try alternative schema
        cursor.execute("SELECT id, session_id, role, text FROM messages LIMIT 500")
    
    traces = []
    for row in cursor.fetchall():
        msg_id, session_id, role, content = row
        if content and re.search(pattern, content, re.IGNORECASE):
            traces.append({
                "id": msg_id,
                "session_id": session_id,
                "role": role,
                "content": content[:2000],  # truncate
                "timestamp": str(msg_id)
            })
    
    output_file = os.path.join(output_dir, f"hermes_rpa_traces_{datetime.datetime.now().strftime('%Y%m%d')}.jsonl")
    with open(output_file, "w") as f:
        for trace in traces:
            f.write(json.dumps(trace, ensure_ascii=False) + "\n")
    
    conn.close()
    print(f"Extracted {len(traces)} RPA traces to {output_file}")
    return len(traces)

if __name__ == "__main__":
    import datetime
    db = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.hermes/state.db")
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser("~/skillopt-workspace/rpa-trajectories")
    extract_rpa_traces(db, out)
