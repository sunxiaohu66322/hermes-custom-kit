---
name: 103-downloadmover-rename-fix
description: DownloadMover(5556)监控D:\AV→迁移H:\AV_Archive,加原标题+时间戳重命名;修删源占用重试;装ffprobe;改用schtasks托管
created: 2026-07-18
updated: 2026-07-18
status: active
source: claude_code
tags: [103, DownloadMover, 5556, 视频归档, 重命名, schtasks]
decayType: invariant
---

# 103 DownloadMover 视频监控归档 (5556)

**功能:** 监控 `D:\AV` 视频下载完整→复制到 `H:\AV_Archive`→校验→删源。
代码: `D:\SimonApp\DownloadMover\` (app.py主程序/watcher.py watchdog队列/detector.py五层检测/mover.py复制+校验+重命名+删源)

## 主人要求的重命名规则(2026-07-18拍板): 原标题+时间戳
`mover.py` 的 `_stamp_name()`:
- 清洗原标题: 去非法字符`\/:*?"<>|`→`_`, 去重复后缀` (2)`/`_副本`/`[数字]`, 多下划线合并, 限长80
- 加时间戳: `原名_YYYYMMDD_HHMMSS.ext`
- 示例: `AI换脸系列_xx (2).mp4` → `AI换脸系列_xx_20260718_040324.mp4`
- 目标重名时加 `_2/_3` 后缀(`_unique_dst`)

## 修的3个真问题
1. **删源占用WinError 32**: 复制校验成功后删源,改3次重试(间隔2秒等句柄释放),仍失败标记"已归档(源未删)"而非误报"迁移成功"
2. **ffprobe没装→视频校验形同虚设**: 装到 `D:\SimonApp\tools\ffmpeg\bin\ffprobe.exe`(从BtbN/FFmpeg-Builds下载),detector默认查此路径。config.yaml的`ffprobe_path:""`留空=用PATH/默认位置
3. **config.yaml编码**: 之前看着像GBK乱码,实测是**UTF-8**(python -X utf8读正常),只是PowerShell Get-Content在ssh终端GBK codepage显示UTF-8的视觉错觉,不用改

## 启动方式(改schtasks托管)
- 原HKCU Run `DownloadMover5556`(wscript start_downloadmover.vbs)已删
- 改用schtasks `DownloadMover5556`(ONLOGON+RestartCount3+RunLevel Highest,用户HERMES3\Administrator)
- action直接拉`python.exe -X utf8 app.py`,WorkingDirectory=D:\SimonApp\DownloadMover(app.py用`__file__`定位自己,不依赖工作目录)
- API: `http://192.168.0.103:5556/api/status` 返回 `{migrating,processed,queue_size,status}`

## 坑
- vbs的`Run cmd,0,False`中False=不等待,wscript退出可能带走python子进程→别用vbs拉,schtasks直接拉python
- 重写mover.py时**漏了`scan_and_migrate`函数**(app.py第15行import它),导致ImportError启动崩。原函数在mover.py.bak,已补回。重写别人的模块**必须保留所有被import的公开函数**

## 五层检测(detector.py)
临时后缀过滤 → 文件锁检测 → 过小过滤(<1MB) → ffprobe视频时长校验 → 大小稳定(stable_checks=2×30秒)

## 结构化迁移历史 (2026-07-18 加, 主人要的"端口看历史操作记录")
主人要"一个端口看历史操作记录做管理,不需要GUI"——**5556本身已是端口+有web界面**,缺的是结构化历史。加在现有5556上,不另开端口:
- **history.py**: 每次迁移成功/失败写一条JSONL到 `history.jsonl`(持久化,重启不丢)
  - 字段: ts/date/src/dst/name/size/status/delete_source_ok/reason
  - status: `success`(迁移+删源成功) / `archived_no_delete`(归档但删源失败) / `failed`(复制/校验失败)
- **mover.py** 在move_file的返回点调 `history.record(...)`,删源前先取src_size(删了取不到)
- **app.py** 加两个路由:
  - `GET /api/history?date=YYYY-MM-DD&status=success&keyword=文件名&limit=200` 查询(倒序,最新在前)
  - `GET /api/history/stats` 汇总(总数/按状态/按日期14天)
- 测试验证: 真实mp4迁移后 `/api/history/stats` 返回 `{total:1,success:1}` 正确

### 历史查询注意
- curl直接传中文keyword会因没URL编码查不到,浏览器/HTTP客户端正常请求会自动编码,Flask自动解码,正常使用无碍
- history.jsonl 用UTF-8写,PowerShell Get-Content在ssh终端GBK codepage显示成乱码是视觉错觉(python读正确)

