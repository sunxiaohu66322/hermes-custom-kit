---
name: cc-port-scan-all-projects-20260726
description: 鲁班任务A——项目动态扫描器scan_all_projects.py+归档范本扩展规范,替代9123哨兵写死PROJECTS数组
created: 2026-07-26
updated: 2026-07-26
status: active
source: claude_code
tags: [port, sentinel-9123, project-inventory, obsidian, scan, lban]
decayType: decision
---

# 鲁班任务A — 项目动态扫描器 + 归档范本扩展 (2026-07-26)

## 背景
9123哨兵(Sentinel Hub v2, hub_v2.py)的 `project_status_monitor.py` 里 PROJECTS 数组写死19个项目,新项目永远扫不到。端口项目索引体系重建任务A要求改成从 Obsidian 归档目录动态发现。墨工并行改 project_status_monitor.py(读 inventory),我写扫描器+归档范本,写域不重叠。

## 产出

### 1. scan_all_projects.py
- 路径: `/home/simon/.hermes/scripts/memory/scan_all_projects.py`
- 扫描 Obsidian 归档根 `02-项目档案/`(自建资产/依附配置/外部引入/归档存档/扫描附属/方案重构 6个子目录递归 + 顶层散落md)
- 解析每个 .md 的 YAML frontmatter(id/status/host/port/path/type/tags),PyYAML 优先,缺则正则 fallback
- 合并聚合 `_项目元信息.json`(按 path 关联,补 name_cn/purpose/tier/entry/venv/codegraph_path 等富字段)
- 输出 `project_inventory.json`(覆盖旧版),字段: name/purpose/path/host/port/status/type/id/tier/language/entry/venv/codegraph_path/obsidian_archive
- 清洗逻辑:
  - `clean_port`: "无"/空→null, 多端口取第一个, 去行内注释
  - `clean_host`: 归一为 "101"(远端)/"103"(本机windows或linux路径带盘符)/null。path含192.168或host含远端→101
  - `clean_path`: 反斜杠→正斜杠, 去引号注释
  - name 优先级: json name_cn > path basename(无盘符粘连时) > md文件名去A编号前缀 > 文件名

### 2. _项目元信息扩展规范.md
- 路径: `02-项目档案/_项目元信息扩展规范.md`
- 定义 `_项目元信息.json` 标准字段(必填/运行时/CodeGraph/治理4类)
- 字段优先级冲突表(path/port/host 以 .md frontmatter 为权威, name_cn/entry/venv/codegraph_path 以 json 为权威)
- 归档新项目4步流程

## 验证结果
- ✅ `python3 scan_all_projects.py` 跑通
- ✅ 扫描 498 个 .md, 提取 226 个项目 (≥80)
- ✅ 每个项目都有 path (0 个空)
- ✅ 23 个有端口项目都填了 port
- ⏳ 哨兵API验证(墨工重启哨兵后): `curl http://192.168.0.101:9123/api/projects` — 不在我写域

## 避坑
- **frontmatter 是标准 YAML**(非自定义格式),字段 id/status/type/tags/related/host/port/path,PyYAML 直接解析。port/host 取值脏("无"/"windows+linux"/带行内注释),必须清洗不能直传
- **_项目元信息.json 是聚合单文件**(非每项目独立json),按 path 关联。当前~82个老项目有富字段标注,新增归档存档类(94个)无 purpose——预期行为,扫描器本就是发现新项目
- **2个源数据脏path**(A0066/A0080,frontmatter path 字段把含反斜杠的文件名黏连进去,盘符冒号丢失)。扫描器无法救源数据错误,226个里占0.4%,可接受。修源数据不在本任务范围
- **不要过滤"非项目"条目**:归档范本里 A0174 等明确标注"本条目不是项目"(status=archived,正文写非项目目录)。扫描器全收(宁可多一个不漏),哨兵端自己按 status/type 过滤
- **懒刀**:标准库+PyYAML,不装新包。硬编码路径(本工具就是给这台机器用的,不抽配置YAGNI)

## 关联
- 任务根: `/mnt/j/SimonApp/AI-Workspace/active/20260726_端口项目索引体系重建/`
- 墨工并行任务: 改 `project_status_monitor.py` 读 inventory
- 旧真相条目: [[cd-port-project-lookup-truth-20260726]] — 9123哨兵=Sentinel Hub v2,/api/projects返回项目列表
- 端口管理盲区: [[cd-port-manager-103-blind-spot-20260724]]
