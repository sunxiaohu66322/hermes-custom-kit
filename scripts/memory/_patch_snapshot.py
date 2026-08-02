import re
p = "snapshot.py"
txt = open(p, "r", encoding="utf-8").read()

old = '''from pathlib import Path

# === 路径常量（用 pathlib.Path，不用 os.path）===
HERMES_ROOT = Path(r"I:\\.hermes")
MEMORIES_DIR = HERMES_ROOT / "memories"
MEMOS_DB = HERMES_ROOT / "memos-plugin" / "data" / "memos.db"
FACTS_JSON = HERMES_ROOT / "phoenix" / "data" / "memory" / "facts.json"'''

new = '''from pathlib import Path

# === 路径常量（跨平台自适应）===
try:
    from paths import HERMES_ROOT, MEMORIES_DIR, MEMOS_DB, FACTS_JSON
except ImportError:
    HERMES_ROOT = Path(r"I:\\.hermes")
    MEMORIES_DIR = HERMES_ROOT / "memories"
    MEMOS_DB = HERMES_ROOT / "memos-plugin" / "data" / "memos.db"
    FACTS_JSON = HERMES_ROOT / "phoenix" / "data" / "memory" / "facts.json"'''

txt = txt.replace(old, new)
open(p, "w", encoding="utf-8").write(txt)
print("patched snapshot.py")
