---
name: 103-8090-filebrowser-video-share
description: 103的8090端口真相=filebrowser免登录视频共享反代(proxy.py:8090→filebrowser.exe:8091,Root=H:\AV),不是AssetManager;前一会话误把AssetManager塞进8090
created: 2026-07-18
updated: 2026-07-18
status: active
source: claude_code
tags: [103, filebrowser, 8090, 视频共享, schtasks]
decayType: invariant
---

# 103 8090端口真相 = filebrowser 免登录视频共享

**核心事实(纠正交接文档错误):**
- `D:\SimonApp\filebrowser\proxy.py` 监听 **8090**(对外,免登录,自动注入admin JWT到localStorage,流式转发视频支持Range 206)
- `D:\SimonApp\filebrowser\filebrowser.exe` 监听 **127.0.0.1:8091**(后端,只本机回环!外部curl 8091必返回000=正常)
- filebrowser Root目录 = `H:\AV`(从filebrowser.db读出,配置都在db里)
- admin密码: `Simon@admin2026`(proxy.py里硬编码)

**2026-07-17前一会话搞错了方向:** 它以为8090挂的是AssetManager,把`D:\SimonApp\core\资产管理\web\app.py`启动占了8090,把真正的filebrowser proxy挤掉。主人打开8090看到的是"资产管理器"空壳,不是视频共享界面。

## 恢复方案(schtasks托管,脱离ssh session)
- 停掉错误占用8090的AssetManager进程,删HKCU Run键`AssetManager8090`
- 注册schtasks `FilebrowserAutoStart`(ONLOGON+RestartCount3+RunLevel Highest,用户HERMES3\Administrator)
- action直接拉`filebrowser.exe -d filebrowser.db` + `python.exe -X utf8 proxy.py`(不经过vbs/wscript,否则wscript退出带走子进程)
- 启动脚本: `D:\SimonApp\filebrowser\start_filebrowser.ps1` + `start_inner.ps1`

## 关键坑(SSH启动常驻进程)
**SSH非交互session启动的子进程会随session退出被杀。** 治本必须用schtasks计划任务(ONDEMAND/ONLOGON),不能用Start-Process/wscript/HKCU Run直连拉。
- filebrowser的proxy.py之前用Start-Process起,HTTP活一下就死=这个原因
- PowerShell命令行带`-like '*xxx*'`在ssh单引号嵌套里必炸(bash吞单引号),**治本用base64传整个.ps1脚本**执行

## 验证(端到端)
- `curl http://192.168.0.103:8090/api/resources/` 返回H:\AV根目录列表(av-d/短视频)=正常
- 8091外部curl=000是**正常的**(只绑127.0.0.1),别误判故障

## AssetManager去留
主人拍板:停掉让位8090。AssetManager代码保留在`D:\SimonApp\core\资产管理\web\`,自启键已删,要恢复需另起端口(如8092)。
