--- 
name: duoduo-anti-detect
description: 多多探客V2.8.0反风控方案——Playwright明文层注入反检测参数+JS指纹混淆，不改.pyd核心代码
created: 2026-07-30
updated: 2026-07-30
status: active
source: hermes
tags: [playwright, anti-detect, fingerprint, pinduoduo, pdd]
decayType: derived
---

# 多多探客反风控经验胶囊

## 触发场景
拼多多风控标记IP，多多探客所有账号登录采集失败。

## 判断与行动
1. 多多探客=PyInstaller+Cython(.pyd不可改)+Playwright+PyQt6
2. .pyd不能反编译，但Playwright的_browser_type.py和_browser_context.py是明文Python
3. 切入点：launch()/launch_persistent_context()方法注入chromium反检测启动参数
4. _initialize()方法自动add_init_script注入反检测JS
5. JS实现：Canvas噪声+WebGL随机化+Navigator覆盖+AudioContext干扰+隐藏webdriver

## 避坑
- WSL无法直接访问Windows UNC路径(\\SERVER\share)，需sudo mount -t cifs
- 挂载: sudo mount -t cifs "//IP/share" /mnt/xxx -o username=X,password="",uid=1000,gid=1000,iocharset=utf8
- powershell.exe -c传中文路径乱码，用Python subprocess
- 补丁部署后需重启多多探客才生效
- 原始文件必须先备份(_backup_anti_detect目录)，支持一键回滚

## 详情指针
memos: 项目路径 /mnt/j/SimonApp/AI-Workspace/20260730_duoduo_anti_detect/
Web UI: http://192.168.0.103:9135

## 更新 2026-07-31
- 9135端口被Windows IP Helper (iphlpsvc, PID 4208)占用，但实际上WSL2可以同时绑定
- WSL2绑定0.0.0.0:9135后，192.168.0.103:9135正确转发到WSL服务
- 服务启动方式: setsid + nohup python3 server.py (脱离终端，不会因终端关闭被杀)
- /mnt/duoduo/ SMB挂载丢失不影响Web UI启动，只影响deploy/status接口
- 端口9136/9137有不明原因的连接拒绝问题，9135反而能正常工作
