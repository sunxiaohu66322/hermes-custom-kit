#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scan_all_projects.py — 鲁班任务A
扫描 Obsidian 归档目录，从 .md frontmatter 动态发现所有项目，
合并聚合元信息 json 的富字段，生成 project_inventory.json。

输出: /home/simon/.hermes/scripts/memory/project_inventory.json (覆盖旧版)

数据源:
  1. 归档根: 02-项目档案/ 下所有 .md 的 frontmatter (id/status/host/port/path/...)
  2. 聚合元信息: 02-项目档案/_项目元信息.json (按 path 关联, 补 name_cn/purpose/tier/...)

懒刀规则: 标准库 + PyYAML(已装); 若 PyYAML 缺失, frontmatter 用正则 fallback。
"""
import json
import os
import re
import sys
from datetime import datetime

# ponytail: 硬编码关键路径，本工具就是给这台机器用的，不抽配置
# 自动检测运行环境: WSL 用 /mnt/g/... , Windows 命令行用 G:\...
import platform
if platform.system() == "Windows":
    ARCHIVE_ROOT = r"G:\Users\Administrator\Documents\BaiduSyncdisk\obsidian\10-AI互动库\02-项目档案"
else:
    ARCHIVE_ROOT = "/mnt/g/Users/Administrator/Documents/BaiduSyncdisk/obsidian/10-AI互动库/02-项目档案"
META_JSON = os.path.join(ARCHIVE_ROOT, "_项目元信息.json")
if platform.system() == "Windows":
    OUTPUT_JSON = r"/home/simon/.hermes\scripts\memory\project_inventory.json"
else:
    OUTPUT_JSON = "/home/simon/.hermes/scripts/memory/project_inventory.json"

# 需要扫描的子目录 (顶层散落的 .md 也算)
SCAN_SUBDIRS = ["自建资产", "依附配置", "外部引入", "归档存档", "扫描附属", "方案重构"]

# host 归一表: 把脏取值映射成 101/103/null
# ponytail: 简单启发式——含 101 或 192.168 视为远端 101; 其余 windows/linux 视为 103 本机
HOST_MAP_HINT_101 = ("101", "192.168", "远端", "remote")


def parse_frontmatter(text):
    """解析 YAML frontmatter。优先 PyYAML, 失败用正则。

    frontmatter 形如:
        ---
        id: A0001
        status: active
        tags: [api, ai]
        port: 8090
        ---
    """
    m = re.match(r"^---\s*\n(.*?)\n---\s*(?:\n|$)", text, re.DOTALL)
    if not m:
        return {}
    block = m.group(1)
    try:
        import yaml  # 已装则用, 解析更准
        data = yaml.safe_load(block)
        return data if isinstance(data, dict) else {}
    except Exception:
        # 正则 fallback: 逐行解析 key: value (tags 数组特殊处理)
        data = {}
        cur_key = None
        for line in block.splitlines():
            # 跳过注释
            stripped = line.split("#", 1)[0].strip()
            if not stripped:
                continue
            kv = re.match(r"^([\w_]+)\s*:\s*(.*)$", stripped)
            if kv:
                k, v = kv.group(1), kv.group(2).strip()
                # 去引号
                if (v.startswith("'") and v.endswith("'")) or (v.startswith('"') and v.endswith('"')):
                    v = v[1:-1]
                # tags: [a, b] → 列表
                if v.startswith("[") and v.endswith("]"):
                    v = [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
                data[k] = v
                cur_key = k
            elif line.startswith("  -") and cur_key:
                # 多行列表项
                if not isinstance(data[cur_key], list):
                    data[cur_key] = [data[cur_key]] if data[cur_key] else []
                data[cur_key].append(line.strip("- ").strip().strip("'\""))
        return data


def clean_port(raw):
    """从脏 port 字段提取数字端口。无/空 → None; 多端口取第一个。

    例: "无"→None, "8090"→8090, "8766,8767"→8766, "8090  # 注释"→8090
    """
    if raw is None:
        return None
    s = str(raw).split("#", 1)[0].strip()  # 去行内注释
    if s in ("", "无", "null", "None", "端口/无", "端口号 / 无", "端口/无"):
        return None
    # 找第一个 1-5 位数字
    m = re.search(r"\b(\d{2,5})\b", s)
    return int(m.group(1)) if m else None


def clean_host(raw, path_hint=""):
    """归一 host 为 "101" / "103" / None。

    规则:
      - path 或 host 含 101/192.168/远端 → "101"
      - host 含 linux 且本机 → "103" (linux 项目多在 101, 但路径若为 D:/I:/G: 视为本机 103)
      - host 含 windows → "103" (本机就是 windows 103)
      - 无法判断 → None
    """
    if raw is None:
        raw = ""
    s = str(raw).split("#", 1)[0].strip()
    path_str = str(path_hint or "")

    # 远端信号优先
    if any(h in s for h in HOST_MAP_HINT_101) or "192.168" in path_str:
        return "101"
    # windows 本机
    if "windows" in s.lower() or re.match(r"^[A-Z]:[\\/]", path_str):
        return "103"
    # 纯 linux 但路径是 windows 盘符 → 算本机 103; 否则视为远端
    if "linux" in s.lower():
        if re.match(r"^[A-Z]:[\\/]", path_str):
            return "103"
        return "101"
    return None


def clean_path(raw):
    """清洗 path: 去注释/引号/反斜杠统一为正斜杠。"""
    if raw is None:
        return ""
    s = str(raw).split("#", 1)[0].strip()
    if (s.startswith("'") and s.endswith("'")) or (s.startswith('"') and s.endswith('"')):
        s = s[1:-1]
    s = s.replace("\\\\", "/").replace("\\", "/").strip()
    return s


def load_meta_json():
    """加载聚合 _项目元信息.json, 按 path 建 lookup。"""
    if not os.path.exists(META_JSON):
        return {}
    try:
        with open(META_JSON, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(f"[warn] 读取 {META_JSON} 失败: {e}", file=sys.stderr)
        return {}
    projects = data.get("projects", []) if isinstance(data, dict) else []
    lookup = {}
    norm_re = re.compile(r"[\\/]")
    for p in projects:
        if not isinstance(p, dict):
            continue
        path = p.get("path", "")
        if not path:
            continue
        # 归一 key 做匹配 (正斜杠+小写)
        key = norm_re.sub("/", str(path)).lower()
        lookup[key] = p
    return lookup


def path_key_match(lookup, md_path):
    """在 meta lookup 里找 md_path 对应条目 (路径归一后匹配)。"""
    if not md_path:
        return None
    norm_re = re.compile(r"[\\/]")
    k = norm_re.sub("/", md_path).lower()
    if k in lookup:
        return lookup[k]
    # 尾部斜杠兜底
    return lookup.get(k.rstrip("/")) or lookup.get(k + "/")


def scan():
    lookup = load_meta_json()
    projects = []
    seen_paths = set()
    md_count = 0

    # 归档根顶层散落 md + 各子目录递归
    scan_dirs = [ARCHIVE_ROOT] + [os.path.join(ARCHIVE_ROOT, d) for d in SCAN_SUBDIRS]
    scan_dirs = [d for d in scan_dirs if os.path.isdir(d)]

    for root in scan_dirs:
        for dirpath, _dirs, files in os.walk(root):
            for fn in files:
                if not fn.lower().endswith(".md"):
                    continue
                md_count += 1
                md_path = os.path.join(dirpath, fn)
                try:
                    with open(md_path, "r", encoding="utf-8") as f:
                        text = f.read()
                except Exception as e:
                    print(f"[warn] 读 {md_path} 失败: {e}", file=sys.stderr)
                    continue
                fm = parse_frontmatter(text)
                # 只收有 path 的项目档案 (排除纯文档/方案类无 path 的)
                raw_path = fm.get("path", "")
                cleaned_path = clean_path(raw_path)
                if not cleaned_path:
                    continue

                # 过滤假项目: 路径必须存在且是目录(不是单文件)
                # WSL路径和Windows路径都试
                check_paths = [cleaned_path]
                if cleaned_path.startswith('/mnt/'):
                    # WSL路径转Windows路径试试
                    win_path = re.sub(r'^/mnt/([a-z])', r':', cleaned_path)
                    check_paths.append(win_path.replace('/', chr(92)))
                elif re.match(r'^[A-Z]:', cleaned_path):
                    # Windows路径转WSL路径试试
                    wsl_path = re.sub(r'^([A-Z]):', lambda m: f'/mnt/{m.group(1).lower()}', cleaned_path)
                    check_paths.append(wsl_path.replace(chr(92), '/'))

                path_valid = False
                for cp in check_paths:
                    if os.path.isdir(cp):
                        path_valid = True
                        break
                if not path_valid:
                    continue  # 路径不存在或不是目录,跳过
                # 过滤假项目: path 末尾是文件扩展名的跳过(这些是文档不是代码项目)
                import re as _re
                _SKIP_EXTS = r'\.(json|md|txt|yaml|yml|toml|ini|conf|bat|sh|ps1|lnk|py|js|ts)$'
                if _re.search(_SKIP_EXTS, cleaned_path, _re.IGNORECASE):
                    continue
                # 过滤路径里含盘符粘连的(如 D:SimonApp 不是 D:/SimonApp)
                if _re.search(r'[A-Z]:[^/\\]', cleaned_path[2:] if cleaned_path[1:3]==':/' else cleaned_path):
                    continue

                # === 假项目过滤 ===
                # 排除: 路径是单个文件(.json/.md/.py/.bat 而非目录)的"项目"
                # 这些是文档/配置说明,不是代码项目
                _ext = os.path.splitext(cleaned_path)[1].lower()
                _FILE_EXTS = {".json", ".md", ".bat", ".vbs", ".ps1", ".txt", ".csv", ".ini", ".cfg"}
                if _ext in _FILE_EXTS:
                    continue
                # 排除: 路径里含 .md/.json 说明文件名粘连 (如 D:SimonApp.claudehooks.json)
                if re.search(r"[A-Z]:[A-Z]", cleaned_path):
                    # 盘符后面直接跟大写字母=路径粘连损坏
                    continue
                # 排除: 路径太短(<3字符)或明显不是目录路径
                if len(cleaned_path) < 4:
                    continue

                # 合并聚合元信息
                meta = path_key_match(lookup, cleaned_path) or {}

                port = clean_port(fm.get("port"))
                host = clean_host(fm.get("host"), cleaned_path)

                # 去重: 同 path 取第一个 (自建资产优先于归档存档)
                if cleaned_path.lower() in seen_paths:
                    continue
                seen_paths.add(cleaned_path.lower())

                # name 优先级: json name_cn > .md frontmatter(无) > md 文件名去A编号前缀 > path basename
                # ponytail: basename 遇脏源数据(如 A0066 path 粘连)会出怪串, 文件名更稳
                fname_no_id = re.sub(r"^A\d{4}-", "", fn[:-3])  # 去 .md + A编号前缀
                basename = os.path.basename(cleaned_path)
                # basename 看着正常(无盘符冒号粘连)才用, 否则退化文件名
                name_fallback = basename if basename and not re.search(r"[A-Z]:", basename[1:]) else fname_no_id
                proj = {
                    "name": meta.get("name_cn") or name_fallback or fn[:-3],
                    "purpose": meta.get("purpose", ""),
                    "path": cleaned_path,
                    "host": host,
                    "port": port,
                    "status": fm.get("status", meta.get("active", "active")),
                    "type": fm.get("type", ""),
                    "id": fm.get("id", ""),
                    "tier": meta.get("tier", ""),
                    "language": meta.get("language", ""),
                    "entry": meta.get("entry", ""),
                    "venv": meta.get("venv", ""),
                    "codegraph_indexed": meta.get("codegraph_indexed", False),
                    "codegraph_path": meta.get("codegraph_path", ""),
                    "obsidian_archive": os.path.relpath(md_path, ARCHIVE_ROOT).replace("\\", "/"),
                    "fm_host_raw": fm.get("host", ""),
                    "fm_port_raw": fm.get("port", ""),
                }
                projects.append(proj)

    return projects, md_count


def main():
    global ARCHIVE_ROOT
    # 自动修正: Windows 命令行下可能需要用反斜杠
    if not os.path.isdir(ARCHIVE_ROOT) and platform.system() != "Windows":
        # WSL 里试试 Windows 路径
        alt = ARCHIVE_ROOT.replace("/mnt/g/", "G:\\").replace("/", "\\")
        if os.path.isdir(alt):
            ARCHIVE_ROOT = alt
    if not os.path.isdir(ARCHIVE_ROOT):
        print(f"[error] 归档目录不存在: {ARCHIVE_ROOT}", file=sys.stderr)
        sys.exit(1)

    projects, md_count = scan()

    out = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "source": {
            "archive_root": ARCHIVE_ROOT,
            "meta_json": META_JSON,
            "md_scanned": md_count,
        },
        "total_count": len(projects),
        "projects": projects,
    }

    os.makedirs(os.path.dirname(OUTPUT_JSON), exist_ok=True)
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    # 摘要
    with_port = sum(1 for p in projects if p["port"])
    with_host = sum(1 for p in projects if p["host"])
    print(f"[ok] 扫描 {md_count} 个 .md, 提取 {len(projects)} 个项目")
    print(f"     有端口: {with_port}  有host: {with_host}  有path: {len(projects)}/{len(projects)}")
    print(f"     输出: {OUTPUT_JSON}")


if __name__ == "__main__":
    main()
