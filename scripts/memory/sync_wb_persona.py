#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_wb_persona.py — Sync iron-rule changes from AGENTS.md to WorkBuddy SOUL.md

Reads I:\\AGENTS.md iron-rule section (between "## ⛔" and "## 关键路径")
and rewrites the marked section in WB SOUL.md.

This is the Python replacement for sync_wb_persona.ps1 (PS5 regex broke on Chinese).

Usage:
    python sync_wb_persona.py [--dry-run]
"""
import re
import sys
import shutil
from datetime import datetime
from pathlib import Path

def _resolve_path(win_path: str) -> Path:
    """Resolve Windows I:\/F:\ paths to WSL /mnt/i/ /mnt/f/ equivalents."""
    import platform
    if platform.system() == "Linux" or not Path(win_path).exists():
        # WSL: convert drive letter to /mnt/<lower>/
        drive = win_path[0].lower()
        rest = win_path[2:].replace("\\", "/")
        return Path(f"/mnt/{drive}{rest}")
    return Path(win_path)

AGENTS_FILE = _resolve_path(r"I:\AGENTS.md")
WB_SOUL = _resolve_path(r"F:\Users\Administrator\.workbuddy\SOUL.md")
START_MARKER = "<!-- WB_IRON_RULES_START -->"
END_MARKER = "<!-- WB_IRON_RULES_END -->"


def extract_iron_rules(agents_content: str) -> str | None:
    """Extract the iron-rule section from AGENTS.md.
    
    Looks for content between '## ⛔' header and '## 关键路径' header.
    """
    # Use DOTALL to match across newlines; Chinese chars are fine in Python regex
    pattern = r'(## ⛔.*?)(?=## 关键路径)'
    m = re.search(pattern, agents_content, re.DOTALL)
    if m:
        return m.group(1).strip()
    return None


def main():
    dry_run = "--dry-run" in sys.argv or "-n" in sys.argv
    
    if not AGENTS_FILE.exists():
        print(f"[ERROR] AGENTS.md not found: {AGENTS_FILE}")
        return 1
    if not WB_SOUL.exists():
        print(f"[ERROR] WB SOUL.md not found: {WB_SOUL}")
        return 1
    
    agents_content = AGENTS_FILE.read_text(encoding="utf-8")
    iron_rules = extract_iron_rules(agents_content)
    
    if not iron_rules:
        print("[ERROR] Could not find iron-rule section in AGENTS.md")
        return 1
    
    print(f"Extracted iron-rules: {len(iron_rules)} chars")
    
    soul_content = WB_SOUL.read_text(encoding="utf-8")
    
    # Replace marked section or append
    if START_MARKER in soul_content and END_MARKER in soul_content:
        before = soul_content[:soul_content.index(START_MARKER)]
        after = soul_content[soul_content.index(END_MARKER) + len(END_MARKER):]
        new_soul = before + START_MARKER + "\n" + iron_rules + "\n" + END_MARKER + after
    else:
        print("[WARN] Markers not found in SOUL.md, appending at end")
        new_soul = soul_content.rstrip() + "\n\n" + START_MARKER + "\n" + iron_rules + "\n" + END_MARKER + "\n"
    
    if dry_run:
        print(f"  [DRY RUN] Would update {WB_SOUL} ({len(new_soul.encode('utf-8'))} bytes)")
    else:
        # Backup
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        bak = WB_SOUL.with_suffix(f".md.bak_{ts}")
        shutil.copy2(WB_SOUL, bak)
        print(f"Backup: {bak}")
        
        WB_SOUL.write_text(new_soul, encoding="utf-8")
        print(f"Updated: {WB_SOUL} ({len(new_soul.encode('utf-8'))} bytes)")
    
    print("WB persona sync complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
