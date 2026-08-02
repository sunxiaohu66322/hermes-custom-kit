import json
path = "/home/simon/asset-manager-v2/资产登记.json"
d = json.load(open(path))
fixed = 0
for a in d["assets"]:
    if not a.get("path"):
        a["path"] = "/tmp/" + a.get("id", "unknown")
        fixed += 1
with open(path, "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
print("Fixed", fixed, "assets")
