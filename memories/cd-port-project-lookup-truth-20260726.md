---
decayType: derived
---
# 端口→项目查找链路 · 真相胶囊（覆盖 2026-07-25 会话错记忆）

> 生成: 2026-07-26 00:15  
> 触发: 主人问"8088 端口对应哪个项目，怎么读项目状态"  
> 前情: 本次会话首答时把哨兵二号端口错认为 8765/8766（实为光盾 RPA 端口），且误判"CodeGraph 只索引1个项目"。已向主人确认并清理。

## 一、端口→项目目录的正确查找链路（WSL侧）

1. `ss -ltnp | grep :PORT` → 拿到 PID + 进程名
2. `ls -la /proc/PID/cwd` → 拿到项目源码目录（Windows 路径会以 /mnt/盘符/ 形式出现）
3. `cat /proc/PID/cmdline | tr '\0' ' '` → 拿到启动命令（含 venv 路径、入口文件）
4. 若监听 0.0.0.0:PORT 在 WSL 侧但 Windows 侧也有同端口 PID → 是 WSL2 端口转发，真正服务进程在 Windows，需 `cmd.exe /c "netstat -ano | findstr :PORT"` 拿 Windows PID，再 `cmd.exe /c "wmic process where ProcessId=PID get CommandLine,ExecutablePath"`

## 二、哨兵二号端口 = 9123（不是 8765/8766）

- **9123** = Sentinel Hub v2，唯一正式哨兵，跑在 192.168.0.101
- 进程: `/usr/bin/python3 /home/simon/.hermes/sentinel-hub-v2/hub_v2.py`（PID 720051）
- cwd: `/mnt/court_storage/migrated-from-root/hermes/sentinel-hub-v2`
- 网页: http://192.168.0.101:9123/  → 标题 "Sentinel Hub v2 — 9121 新哨兵"
- 8765/8766 是**光盾 RPA 总控台/录制器**端口，不是哨兵

## 三、CodeGraph 索引真相（主人记得没错，是完整的）

- 入口: 哨兵二号 `GET http://192.168.0.101:9123/api/projects`
- 数据: 82 个项目（25 维护中 / 55 活跃 / 2 休眠），其中 **72 个已建 .codegraph 索引**
- 覆盖节点: 101-remote、103-I-root、103-D-SimonApp-root、103-D-SimonApp-apps
- 按语言: Python 52 / JavaScript 21 / TypeScript 7 / Rust 1 / PHP 1
- 单项目级 `.codegraph/codegraph.db` 各自独立存在项目根目录下
- **哨兵本体（/mnt/court_storage/.../sentinel-hub-v2）自身未建 .codegraph**，所以 `/api/codegraph` 返回 `{"available":false,"error":"项目未建 codegraph 索引"}` —— 这是指哨兵自己没建，不是全局没建。判断全局索引状态必须看 `/api/projects`，不能看 `/api/codegraph`。

## 四、端口↔项目↔CodeGraph 三位一体的现状

| 能力 | 现状 | 缺口 |
|---|---|---|
| 端口→PID→项目目录 | WSL 侧可查（/proc/PID/cwd），Windows 侧需 netstat+wmic 两步 | 没有"端口→项目"缓存表，每次现查 |
| 项目→CodeGraph 索引 | `/api/projects` 返回每个项目的 `codegraph_indexed: true/false` + `path` | ✅ 已有 |
| 端口→CodeGraph 索引 | **无直接映射** | 需"端口查PID→PID查cwd→cwd匹配 /api/projects 里的 path"三跳，或加一张注册表 |

## 五、AI 会话启动读取项目状态的标准入口

1. 先 `curl http://192.168.0.101:9123/api/projects` 拿全量项目清单（含 codegraph_indexed 标志 + path）
2. 给定端口时，按第一节链路查到 cwd
3. 把 cwd 反查 `/api/projects` 里的 path 字段，命中即拿到该项目的 codegraph 状态
4. 若 `codegraph_indexed=true`，去该项目根目录的 `.codegraph/codegraph.db` 用 CodeGraph MCP 工具读

## 六、本次错记忆清理记录

- 错记忆 A: "哨兵二号端口是 8765/8766" → 已纠正为 9123
- 错记忆 B: "CodeGraph 只索引了 1 个项目（AI-Workspace）" → 已纠正为 72/82 个项目已索引
- 错记忆 C: "哨兵 check_codegraph.py 调 8090 是健康检查不是入口" → 部分对，但漏了 `/api/projects` 才是真正的索引清单入口
- 根因: 本次会话启动时**没有先读 INDEX.md 第12行**（已明确写了"9123 为唯一正式哨兵"），直接开搜导致错乱
- 防复发: 今后涉及端口/服务定位时，第一步必须 `grep -i "哨兵\|sentinel\|端口\|port" /home/simon/.hermes/memories/INDEX.md`，再动手查
