#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_rule_sync.py — 检查全部8个Code Agent是否引用了 shared_rules.md

每天跑一次，未引用则告警。
退出码: 0=全部同步, 1=有不一致
"""
import sys
import json
from pathlib import Path

SHARED_RULES = "shared_rules"

# 8个Code Agent的配置文件（按 shared-code-agent-roster.md 分类）
AGENTS = [
    ("Claude Code (Win)",     [r"F:\Users\Administrator\.claude\CLAUDE.md"]),
    ("Codex Desktop (Win)",   [r"I:\.codex\AGENTS.md", r"F:\Users\Administrator\AGENTS.md"]),
    ("ZCode",                 [r"C:\Users\Administrator\.zcode\v2\AGENTS.md", r"C:\Users\Administrator\.zcode\v2\config.json"]),
    ("Trae CN",               [r"I:\.trae\rules\global-rules.md"]),
    ("Hermes 主控",            [r"/home/simon/.hermes\SOUL.md"]),
    ("OpenClaw",              [r"E:\OpenClawDev\SOUL.md", r"E:\AppData\clawd\SOUL.md"]),
    ("Claude Code (WSL)",     ["/home/simon/.claude/CLAUDE.md"]),
    ("Codex (WSL)",           ["/home/simon/.codex/AGENTS.md"]),
]

def _resolve(path_input):
    """Windows路径自动转WSL路径，返回 Path 对象"""
    s = str(path_input)
    p = Path(s)
    if p.exists():
        return p
    # Windows I:\ → WSL /mnt/i/
    if len(s) >= 3 and s[1:3] == ':\\':
        drive = s[0].lower()
        rest = s[3:].replace('\\', '/')
        wsl = Path(f'/mnt/{drive}') / rest
        if wsl.exists():
            return wsl
    return p  # 返回原路径（不存在也会显示）

def check_agent(name, paths):
    """检查agent配置文件是否引用shared_rules"""
    for ps in paths:
        try:
            p = _resolve(ps)
            if p.is_symlink():
                p = p.resolve()
            if p.exists():
                content = p.read_text(encoding="utf-8", errors="replace")
                if SHARED_RULES in content or "shared_rules" in content or "归档铁律" in content:
                    return True, str(p)
        except Exception:
            continue
    return False, ", ".join(str(_resolve(ps)) for ps in paths)

def main():
    print("=" * 60)
    print("8 Code Agent 归档铁律同步检查")
    print("=" * 60)
    
    all_synced = True
    for name, paths in AGENTS:
        synced, location = check_agent(name, paths)
        icon = "✓" if synced else "✗"
        print(f"  {icon} {name:25s} {location}")
        if not synced:
            all_synced = False
    
    print("=" * 60)
    if all_synced:
        print("✓ 全部8个Code Agent已注入归档铁律")
    else:
        print("✗ 有agent未注入归档铁律，需手动添加")
    return 0 if all_synced else 1

if __name__ == "__main__":
    sys.exit(main())
