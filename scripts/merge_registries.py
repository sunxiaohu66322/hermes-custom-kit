#!/usr/bin/env python3
"""Merge v1 (2062 assets) into v2 (251 assets) registry, deduplicate by path."""

import json
from datetime import datetime

V1 = "/home/simon/asset-manager/资产管理/资产登记.json"
V2 = "/home/simon/asset-manager-v2/资产登记.json"

with open(V1, "r", encoding="utf-8") as f:
    v1_data = json.load(f)
with open(V2, "r", encoding="utf-8") as f:
    v2_data = json.load(f)

v1_assets = v1_data.get("assets", [])
v2_assets = v2_data.get("assets", [])

print(f"v1: {len(v1_assets)} assets")
print(f"v2: {len(v2_assets)} assets")

# Index v2 by path for dedup
v2_by_path = {}
for a in v2_assets:
    p = a.get("path", "")
    if p:
        v2_by_path[p] = a

# Index v2 by id for id collision check
v2_ids = {a["id"] for a in v2_assets}

merged = list(v2_assets)  # Start with all v2 assets
added = 0
skipped = 0

# v2 field template for v1 assets that need upgrading
v2_fields = {
    "backup_status": "none",
    "depended_by": [],
    "depends_on": [],
    "health_detail": "",
    "last_backup": None,
    "preset": None,
    "source_ref": "",
    "source_type": "local",
    "source_version": "unknown",
    "update_status": "unknown",
    "remote_version": None,
}

for a in v1_assets:
    path = a.get("path", "")
    if not path:
        skipped += 1
        continue

    # Skip if v2 already has this path
    if path in v2_by_path:
        skipped += 1
        continue

    # Convert v1 asset to v2 format
    new_asset = {}
    # Copy common fields
    for field in ["id", "name", "path", "category", "description", "tags",
                   "status", "host", "created", "updated", "source",
                   "auto_start", "health_status", "last_health_check",
                   "detail_file", "backup_path", "shortcut_num"]:
        if field in a:
            new_asset[field] = a[field]

    # Add missing v2 fields
    for field, default in v2_fields.items():
        if field not in new_asset:
            new_asset[field] = default

    # Fix id collision
    if new_asset.get("id") in v2_ids:
        max_num = max(int(x[1:]) for x in v2_ids if x[1:].isdigit()) if v2_ids else 0
        new_id = f"A{max_num + 1:04d}"
        new_asset["id"] = new_id
        v2_ids.add(new_id)
    else:
        v2_ids.add(new_asset["id"])

    # Ensure tags is a list
    if isinstance(new_asset.get("tags"), str):
        new_asset["tags"] = [t.strip() for t in new_asset["tags"].split(",") if t.strip()]

    merged.append(new_asset)
    added += 1

# Sort by id
merged.sort(key=lambda a: a.get("id", ""))

# Write merged result
output = {"assets": merged}
with open(V2, "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"Added: {added}")
print(f"Skipped (duplicate path): {skipped}")
print(f"Total merged: {len(merged)}")
print(f"Written to: {V2}")
