---
name: cd-windows-shutdown-hang-fix
description: Windows关机/睡眠卡在"切换登录状态"的根因诊断与修复+定时睡眠GUI工具
created: 2026-07-28
updated: 2026-07-28
status: active
tags: [windows, shutdown, sleep, powercfg, task-scheduler, gui, powershell]
decayType: derived
---

# Windows关机/睡眠卡住修复 + 定时睡眠GUI

## 问题
主机HERMES3(Windows 10)关机/重启/睡眠都卡在"切换登录状态"，需要79-112秒才能完成（正常5-10秒）。

## 根因
1. **AutoEndTasks未设置** - Windows默认无限等待卡住的程序响应logoff
2. **6个nssm服务**(HermesGateway/DouyinMCP/XunfeiProxy等)关机时逐个停止，每个可能卡住
3. **Tabbit 6进程+微信+向日葵+Trae** 不响应logoff通知
4. **WaitToKillServiceTimeout默认30秒** - 服务停止超时太长

## 修复
注册表导入(fix_shutdown_hang.reg):
- AutoEndTasks=1 (自动杀卡死程序)
- WaitToKillAppTimeout=5000 (5秒强杀应用)
- HungAppTimeout=3000 (3秒判定无响应)
- WaitToKillServiceTimeout=5000 (5秒强杀服务)

## GUI工具
SleepManager.ps1 (722行PowerShell+WinForms):
- 定时睡眠(默认03:00) + 睡前自动关闭阻止程序
- 定时唤醒(默认09:00, 需BIOS RTC Wake)
- 立即睡眠/修复关机卡住/诊断面板
- 桌面启动: StartSleepManager.bat
- 源码: J:\SimonApp\AI-Workspace\archive\20260728_sleep_manager\

## 诊断方法
- Get-WinEvent Kernel-Power 109(关机发起) vs Kernel-General 12(启动完成) 的时间差
- powercfg -requests (需管理员) 查看阻止睡眠的设备/进程
- Get-Process 查可疑进程内存占用
- 事件日志Application Hang(1002) / Application Error(1000)

## 关键教训
- WSL调Windows PowerShell时环境变量(NPM_CONFIG_PREFIX等)会注入导致PS解析错误，用脚本文件或EncodedCommand避免
- Python写PowerShell脚本用r-string+分块追加，避免heredoc转义地狱
- PowerShell脚本需UTF-8 BOM才能正确显示中文
- VBS不支持UTF-8，创建快捷方式用PowerShell WScript.Shell COM对象
