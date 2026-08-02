---
name: cd-port-keeper-sentinel-integration
description: 101哨兵端口保活模块——每10分钟SSH检查103关键端口,挂了自动重启,配置在config_v2.yaml
created: 2026-08-01
updated: 2026-08-01
status: active
source: codex
tags: [port-keeper, sentinel, auto-restart, filebrowser, 101, 103, ssh]
decayType: invariant
---

# 端口保活模块 Port Keeper — 101哨兵集成

## 触发
- 103上某服务端口断了需要自动恢复
- 主人说"接入端口保活模块" / "加到哨兵" / "103端口保活"

## 判断
- 103上的服务不是Windows服务,是脚本/Python进程启动的,没有守护机制
- 101哨兵(sentinel-agent-test)已有SSH到103的能力,在其daemon线程里加端口保活最合理
- 10分钟间隔对系统压力可忽略(1次SSH netstat -ano,2-3秒完成)

## 行动
- 模块文件: `101:/home/simon/.hermes/sentinel-hub-v2/port_keeper.py`
- 配置文件: `101:/home/simon/.hermes/sentinel-hub-v2/config_v2.yaml` 的 `port_keeper.watch_list` 段
- 集成方式: agent_function_test.py 主循环里开 daemon 线程,每 PORT_KEEPER_INTERVAL(600s) 跑一轮
- 检查方式: SSH到103跑 `netstat -ano | findstr :端口 | findstr LISTENING`
- 重启方式: SSH到103跑 PowerShell `Start-Process` 后台隐藏窗口启动
- 验证: 重启后等 wait_sec 秒,再检查端口
- 冷却: 同端口重启间隔 cooldown 秒(默认600),避免反复重启
- 状态文件: `port_keeper_state.json` 记录每个端口最后检查时间+状态
- 日志文件: `port_keeper.log`(只在异常/修复时写)

## 后续加服务接口
改 `config_v2.yaml` 的 `port_keeper.watch_list`,加一段:
```yaml
- id: xxx_service          # 唯一ID
  name: "显示名"
  port: 端口号
  check_method: netstat     # 或 http
  check_url: ""             # http方式时填
  restart_cmd: 'SSH到103执行的重启命令(PowerShell Start-Process格式)'
  wait_sec: 5               # 重启后等待秒数
  cooldown: 600             # 冷却秒数
  enabled: true
```
不用改任何代码,下轮检查自动生效(配置每轮重新读取)。

## 当前监控端口(2026-08-01)
| 端口 | 服务 | 重启命令 |
|------|------|---------|
| 8090 | FileBrowser反代(proxy.py) | Start-Process python.exe proxy.py |
| 8091 | FileBrowser后端(filebrowser.exe) | Start-Process filebrowser.exe |
| 19001 | OpenClaw网关 | oc-gateway-start.bat |
| 8648 | Hermes WebUI | nssm restart HermesWebUI |

## 避坑
- ❌ HTTP检查OpenClaw 19001 → 返回000(curl超时),端口实际在监听 → 改用netstat检查
- ❌ 端口保活放在agent_function_test主循环体里 → 被CHECK_INTERVAL(2小时)卡住 → 改成daemon线程独立10分钟循环
- ❌ f-string里嵌套引号 `f'{w["port"]}'` → Python 3.10不支持 → 提取到变量
- ❌ SSH key认证到103 → Permission denied → 用sshpass(与agent_function_test.py一致)

## 涉及文件
- 101: /home/simon/.hermes/sentinel-hub-v2/port_keeper.py (新增)
- 101: /home/simon/.hermes/sentinel-hub-v2/config_v2.yaml (修改,加port_keeper段)
- 101: /home/simon/.hermes/sentinel-hub-v2/agent_function_test.py (修改,加daemon线程)
- 101: /home/simon/.hermes/sentinel-hub-v2/port_keeper_state.json (运行时生成)
- 101: /home/simon/.hermes/sentinel-hub-v2/port_keeper.log (运行时生成)
- J盘: /mnt/j/SimonApp/AI-Workspace/archive/20260801_port_keeper/ (完整源码+README)
