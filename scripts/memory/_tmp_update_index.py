# -*- coding: utf-8 -*-
import io, os, shutil, time
idx = r"/home/simon/.hermes\memories\INDEX.md"
bak = idx + ".bak-envvarconflict-%s" % time.strftime("%Y%m%d_%H%M%S")
shutil.copy2(idx, bak)
with io.open(idx, "r", encoding="utf-8") as f:
    content = f.read()
new_entry = "- [cc-switch-env-var-conflict](cc-switch-env-var-conflict.md) — 注册表用户环境变量 OPENAI_API_KEY 会劫持 Codex CLI(优先级>auth.json);cc-switch弹冲突即此因;删HKCU\Environment+重启explorer+从Task Scheduler重启cc-switch;2026-07-20"
# 找 cc-switch-control-mode-truth 行,在其后插入
marker = "cc-switch-control-mode-truth"
if marker in content and "cc-switch-env-var-conflict" not in content:
    lines = content.split("\n")
    for i, ln in enumerate(lines):
        if "cc-switch-control-mode-truth" in ln and "env-var-conflict" not in ln:
            lines.insert(i+1, new_entry)
            break
    content = "\n".join(lines)
    tmp = idx + ".tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    os.replace(tmp, idx)
    print("INDEX_UPDATED")
    print("BAK=" + bak)
elif "cc-switch-env-var-conflict" in content:
    print("ALREADY_EXISTS")
else:
    print("MARKER_NOT_FOUND")
