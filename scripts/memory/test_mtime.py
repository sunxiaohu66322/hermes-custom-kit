#!/usr/bin/env python3
"""测试 parse_mtime_103 能不能查到103节点的文件mtime"""
import sys
sys.path.insert(0, '/home/simon/.hermes/scripts/memory')
from project_status_monitor import parse_mtime_103, ssh_run_103
import shlex

# 测试1: 直接调用parse_mtime_103
print("=== 测试1: parse_mtime_103('D:/SimonApp/apps/mindflow') ===")
r = parse_mtime_103('D:/SimonApp/apps/mindflow')
print(f"结果: {r}")
print()

# 测试2: 直接看ssh_run_103返回值（简单命令）
print("=== 测试2: ssh_run_103 简单命令 hostname ===")
rc, out, err = ssh_run_103('hostname', timeout=10)
print(f"rc={rc}, out={out!r}, err={err!r}")
print()

# 测试3: PowerShell命令查mtime（用shlex.quote看转义后什么样）
print("=== 测试3: PowerShell查mtime ===")
ps_cmd = 'powershell -Command "(Get-Item D:\\SimonApp\\apps\\mindflow).LastWriteTime.ToString(\'o\')"'
print(f"原始命令: {ps_cmd}")
print(f"shlex.quote后: {shlex.quote(ps_cmd)}")
rc, out, err = ssh_run_103(ps_cmd, timeout=20)
print(f"rc={rc}")
print(f"out={out!r}")
print(f"err={err!r}")
print()

# 测试4: 不用管道的简单PowerShell命令
print("=== 测试4: 不用管道的PowerShell命令 ===")
ps_cmd2 = 'powershell -Command "(Get-Item \'D:\\SimonApp\\apps\\mindflow\').LastWriteTime.ToString()"'
print(f"原始命令: {ps_cmd2}")
rc, out, err = ssh_run_103(ps_cmd2, timeout=20)
print(f"rc={rc}")
print(f"out={out!r}")
print(f"err={err!r}")
