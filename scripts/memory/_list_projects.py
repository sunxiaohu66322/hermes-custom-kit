"""列出 project_inventory.json 里所有82个项目的关键字段，方便填元信息"""
import json
from pathlib import Path

p = Path(r"/home/simon/.hermes\scripts\memory\project_inventory.json")
d = json.loads(p.read_text(encoding="utf-8-sig"))
print(f"总数: {d['total_count']}")
print(f"生成时间: {d['generated_at']}")
print("-" * 80)
for i, proj in enumerate(d["projects"], 1):
    print(f"{i:2d}. path={proj['path']}")
    print(f"    lang={proj['language']} active={proj['active']} idx={proj['codegraph_indexed']} files={proj['file_count']}")
