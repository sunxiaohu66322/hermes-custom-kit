import json
import urllib.request
import http.cookiejar

SIYUAN = "http://192.168.0.101:6806"
MEMORY = "http://192.168.0.101:8791"
NB = "20260613163212-trptglx"
DOCS = {
    "overview": "20260613222051-bp7maid",
    "shop": "20260613222052-epclcix",
    "dev": "20260613222052-m8uehha",
    "ops": "20260613222052-gjm3b3d",
    "res": "20260613222053-6lc8nxd",
    "other": "20260613222053-mtzmw8h"
}

cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    urllib.request.HTTPCookieProcessor(cj)
)

def api(path, body=None):
    data = json.dumps(body or {}).encode()
    req = urllib.request.Request(
        f"{SIYUAN}{path}",
        data=data,
        headers={"Content-Type": "application/json"}
    )
    resp = opener.open(req)
    return json.loads(resp.read())

def get_data(url):
    req = urllib.request.Request(url)
    resp = opener.open(req)
    return json.loads(resp.read())

SK = ["doudian", "shop", "product", "order", "tiktok", "furniture", "ecommerce"]
DK = ["code", "bug", "fix", "api", "script", "plugin", "skill", "webhook", "react", "database", "git", "commit", "npm", "node", "typescript", "docker", "python", "luban", "codex", "claude", "frontend", "backend"]
OK = ["server", "linux", "windows", "port", "gateway", "bridge", "webui", "restart", "cron", "monitor", "log", "process", "network", "proxy", "ssh", "disk", "backup", "restore", "upgrade", "update", "config", "hermes", "systemd", "nssm"]
RK = ["github", "benchmark"]

def cat(text):
    t = text.lower()
    if any(k in t for k in SK): return "shop"
    if any(k in t for k in DK): return "dev"
    if any(k in t for k in OK): return "ops"
    if any(k in t for k in RK): return "res"
    return "other"

def clean(s):
    s = s.replace("CC Switch", "后台程序")
    s = s.replace("Codex", "代码助手")
    s = s.replace("Gateway", "网关服务")
    s = s.replace("Bridge", "连接服务")
    s = s.replace("WebUI", "网页界面")
    s = s.replace("plugin", "插件")
    s = s.replace("API", "接口")
    s = s.replace("proxy", "代理")
    s = s.replace("cron", "定时任务")
    s = s.replace("PID", "进程号")
    s = s.replace("Docker", "容器")
    s = s.replace("SSH", "远程连接")
    s = s.replace("systemd", "系统服务")
    s = s.replace("Telegram", "消息平台")
    s = s.replace("SiYuan", "笔记")
    s = s.replace("鲁班", "编程助手")
    s = s.replace("DeepSeek", "审核助手")
    s = s.replace("mimo-v2.5-pro", "主模型")
    s = s.replace("session", "会话")
    s = s.replace("token", "字数")
    s = s.replace("127.0.0.1", "本机")
    import re
    s = re.sub(r"192\.168\.0\.\d+", "服务器", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

print("1. Get memories...")
mem_data = get_data(f"{MEMORY}/api/memories?limit=500")
mems = mem_data.get("memories", [])
print(f"   {len(mems)} memories")

print("2. Categorize...")
groups = {"shop": [], "dev": [], "ops": [], "res": [], "other": []}
for m in mems:
    c = m.get("content", "")
    groups[cat(c)].append({
        "content": c[:300],
        "ts": m.get("timestamp", "")
    })
for k, v in groups.items():
    print(f"   {k}: {len(v)}")

print("3. Login...")
api("/api/system/loginAuth", {"authCode": "hermes2026"})
print("   OK")

print("4. Update docs...")
from datetime import datetime
now = datetime.now()
ds = now.strftime("%Y-%m-%d %H:%M")

om = f"# 任务总览\n\n**更新时间**: {ds}\n\n---\n\n"
om += f"共 {len(mems)} 条记录\n\n"
om += "| 类别 | 数量 | 说明 |\n|------|------|------|\n"
om += f"| 电商 | {len(groups['shop'])} | 店铺运营、商品管理 |\n"
om += f"| 开发 | {len(groups['dev'])} | 系统开发、问题修复 |\n"
om += f"| 运维 | {len(groups['ops'])} | 服务器管理、系统维护 |\n"
om += f"| 学习 | {len(groups['res'])} | 技术学习、工具使用 |\n"
om += f"| 其他 | {len(groups['other'])} | 其他杂项 |\n\n---\n\n## 最近进展\n\n"

all_items = []
for v in groups.values():
    all_items.extend(v)
all_items.sort(key=lambda x: x.get("ts", ""), reverse=True)

for it in all_items[:10]:
    c = clean(it["content"])
    s = c[:60] + "..." if len(c) > 60 else c
    om += f"- {s}\n"

r1 = api("/api/block/updateBlock", {"id": DOCS["overview"], "dataType": "markdown", "data": om})
print(f"   overview: {'OK' if r1.get('code') == 0 else 'FAIL'}")

names = {"shop": "电商", "dev": "开发", "ops": "运维", "res": "学习", "other": "其他"}
for k, n in names.items():
    items = groups[k]
    md = f"# {n}\n\n**更新时间**: {ds}\n**任务数量**: {len(items)}\n\n---\n\n"
    
    dg = {}
    for it in items:
        d = (it.get("ts", "") or "")[:10] or "未知"
        if d not in dg:
            dg[d] = []
        dg[d].append(it)
    
    dates = sorted(dg.keys(), reverse=True)
    for date in dates[:7]:
        md += f"## {date}\n\n"
        for it in dg[date][:15]:
            c = clean(it["content"])
            s = c[:80] + "..." if len(c) > 80 else c
            md += f"- {s}\n"
        if len(dg[date]) > 15:
            md += f"- ... 还有 {len(dg[date]) - 15} 个\n"
        md += "\n"
    
    r = api("/api/block/updateBlock", {"id": DOCS[k], "dataType": "markdown", "data": md})
    print(f"   {n}: {'OK' if r.get('code') == 0 else 'FAIL'} ({len(items)})")

print("5. Verify...")
v = api("/api/filetree/listDocsByPath", {"notebook": NB, "path": "/"})
docs = v.get("data", {}).get("files", [])
print(f"   Docs: {len(docs)}")
for d in docs:
    print(f"   - {d.get('name')} ({d.get('id')})")
print("Done!")
