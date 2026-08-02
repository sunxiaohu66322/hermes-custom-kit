---
name: baidu-netdisk-cleanup-temp
description: 百度网盘 MCP 临时删除授权（星云采集包清理任务，2026-07-20）
created: 2026-07-20
updated: 2026-07-20
decayType: episodic
status: active
source: codex
tags: [baidu, netdisk, mcp, cleanup, temporary-auth, video-rescue]
---

## [触发] 星云采集包清理任务

主人要求清理百度网盘"星云采集包"文件夹里根据 TXT 解析包下载出来的
以数字命名的产物包。约束：TXT 解析包不删、视频不删（视频要先下载到
本地并和解析包做数据对接后再清理网盘上的）。图片类产物直接删。

## [判断] 与铁律 cc-baidu-netdisk 冲突，临时突破

铁律 cc-baidu-netdisk 规定"MCP 不能删除网盘文件"。本次为特殊情况，
主人临时授权突破。**不是永久修改铁律**。任务完成后铁律依然有效。

## [行动] 给 fileupload_tool.py 增能

文件：D:\SimonApp\tools\baidu-netdisk-mcp\src\baidu-netdisk\fileupload_tool.py
原只有 upload_file，新增 4 个 @mcp.tool：
- list_dir(dir_path) → 列目录返回 fs_id/isdir/size/server_filename
- get_file_metas(fsids) → 取 dlink 下载链接
- download_file(remote_path, local_path, fs_id) → 下载单文件到本地
- delete_by_fsids(fs_ids) → 按 fs_id 原子删除，不做内容判断

delete 工具故意不做"是否视频"判断，视频抢救由调用方在删除前用
list_dir+download_file 自行完成。Python 312 安装损坏（DLLs 残缺），
已用 C:\Python311 重建 venv，pyproject.toml 改 requires-python>=3.11。

## [避坑] Codex config.toml 要重启才加载新 MCP

新 MCP 配置写进 ~/.codex/config.toml 后当前会话用不了，必须重启 Codex。
Skill Hub Manager 的 MCP 配置存在自己 SQLite 里不同步到 config.toml，
这是"明明管理过却找不到"的根因，详见 cd-skillhub-mcp-governance。

---

## [更新] 2026-07-25 项目归档与工具库

### 独立项目文件夹
`/mnt/j/SimonApp/AI-Workspace/active/20260725_百度网盘星云采集包清理/`

### 可复用 API 工具库
`lib/baidu_netdisk_api.py` — 封装了 list_dir/download_file/delete_by_fsids/get_file_metas/upload_file
后期网盘新需求直接 import:
```python
sys.path.insert(0, ".../lib")
from baidu_netdisk_api import BaiduNetdisk
bd = BaiduNetdisk()  # 自动读token
```

### 数据资产
- `data/packs_list.json` — 全量105,910个数字包清单(30MB),含fs_id/path/container
- `_trash` 19,994个包(已转移待删), `backup-data` 85,916个包(按日期备份)

### 执行状态
- 阶段1(扫描_trash视频): 进行中,tmux session=trash_cleanup
- 桌面监控器: 百度网盘清理监控.bat (双击看进度,断点续传)
- 清理完后需: 撤掉fileupload_tool.py的delete工具,恢复铁律cc-baidu-netdisk

### 网盘目录速查
- /星云采集包/_trash — 19994个待删数字包
- /星云采集包/backup-data/backup_XX-XX/ — 按日期的备份,内含数字包
- /星云采集包/soft/ — 软件工具,不清理
- 数字包结构: ID/规格图+商品主图+详情图+商品视频+商品信息.xlsx

## [更新] 2026-07-25 项目归档

### 项目路径
J盘: `/mnt/j/SimonApp/AI-Workspace/active/20260725_百度网盘星云采集包清理/`

### 可复用 API 工具库
`lib/baidu_netdisk_api.py` — 后期网盘新需求直接 import 即用:
```python
sys.path.insert(0, "J盘项目路径/lib")
from baidu_netdisk_api import BaiduNetdisk
bd = BaiduNetdisk()
bd.list_dir("/路径")  # 列目录
bd.download_file(fs_id=123, local_path="/tmp/x.mp4")  # 下载
bd.delete_by_fsids([123, 456])  # 批量删除
bd.get_file_metas([123])  # 查元信息
```

### 数据资产
- `data/packs_list.json` — 全量105910个数字包清单(30MB)
- `data/video_manifest.json` — 视频清单(扫描后产出)
- `data/delete_log.json` — 删除日志

### 执行状态
- _trash(19994包): 三阶段处理中(扫描视频→下载→删除)
- backup-data(85916包): 待处理,并发脚本已就绪(process_backup_parallel.py)
- 桌面监控器: `百度网盘清理监控.bat`(桌面) 双击看进度,断点续传

### 规模数据
- 总数字包: 105,910个
- _trash: 19,994个 | backup-data: 85,916个
- 含视频比例: ~10-12%
- 推算总视频: ~12,000个, 约165GB
