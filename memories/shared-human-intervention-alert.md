---
decayType: invariant
---
# 人工介入提醒系统(2026-07-30)

## 触发
任何自动化流程碰到需要人工登录(验证码/session过期/RPA卡住)时调用。

## 调用
- HTTP: `curl -X POST http://127.0.0.1:8092/trigger -d '{"site":"","reason":"","url":""}'`
- Python: `from human_intervention_alert import trigger_alert,stop_alert` (路径/home/simon/scripts/human-intervention-alert/)
- 停止: `curl -X POST http://127.0.0.1:8092/stop`
- Win脚本: C:\Users\Administrator\human-intervention\
- systemd: human-intervention-alert.service

## 避坑(血泪)
1. **param()在计划任务中崩溃** — PS1有param()声明时,计划任务-Argument传参导致脚本静默崩溃。去掉param()硬编码路径。
2. **Session 0无音频** — SSH/WMI启动的进程在Session 0,没有音频设备权限。PlaySync不报错但没声音。必须用计划任务Interactive模式。
3. **Add-Type COM在计划任务不可靠** — Core Audio API的COM接口在计划任务session中编译可能失败。用SoundPlayer+Console.Beep替代。
4. **status检查不用CommandLine匹配** — SSH查询命令本身含目标字符串会误匹配。用PID文件检查。
5. **PS1必须UTF-8 BOM** — 无BOM的PS1变量解析失败。
6. **弹窗文本用英文** — 计划任务中中文乱码。

## 详情指针
- Skill: core/human-intervention-alert
- 旧captcha-alert已删除合并
