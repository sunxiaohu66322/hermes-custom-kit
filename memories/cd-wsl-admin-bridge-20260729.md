---
decayType: derived
---
# WSL→Windows 管理员权限永久通道

## 创建日期
2026-07-29

## 背景
WSL 内 sudo 只能提权 Linux root，无法操作 Windows 服务/进程。
通过 Windows 计划任务建立了永久 SYSTEM 级管理员通道。

## 通道架构
1. Windows 计划任务 `HermesAdmin`，以 Administrator 身份运行
2. 触发时执行 `C:\tmp\admin_runner.ps1`
3. `admin_runner.ps1` 读取 `C:\tmp\admin_cmd_content.ps1` 的内容并执行
4. 结果写入 `C:\tmp\admin_output.log`

## WSL 中使用方法
```bash
# 1. 写入要执行的 PowerShell 命令到文件
cat > /tmp/admin_cmd.ps1 << 'EOF'
# 你的 PowerShell 命令
sc.exe stop SomeService
Stop-Process -Name something -Force
EOF

# 2. 复制到 Windows 可访问路径
cp /tmp/admin_cmd.ps1 /mnt/c/tmp/admin_cmd_content.ps1

# 3. 触发计划任务
/mnt/c/Windows/System32/schtasks.exe /Run /TN "HermesAdmin"

# 4. 等待执行（通常5-10秒）
sleep 8

# 5. 读取结果
cat /mnt/c/tmp/admin_output.log
```

## 关键路径
- 计划任务名: HermesAdmin
- 命令文件: C:\tmp\admin_cmd_content.ps1
- 执行器: C:\tmp\admin_runner.ps1
- 日志: C:\tmp\admin_output.log
- schtasks.exe: /mnt/c/Windows/System32/schtasks.exe

## 注意事项
- 每次触发会覆盖之前的命令文件
- 日志是追加模式，包含时间戳
- 任务以 Administrator 身份运行，不是 SYSTEM
- 此通道重启后仍然有效
- 六智能体均可使用
