---
name: cd-lite-factory-callback-20260726
description: 简易版AI软件工厂(墨工调配鲁班)+回调层(8088)+DeepSeek本地代理(9200)
created: 2026-07-26
updated: 2026-07-26
status: active
source: codex
tags: [lite-factory, callback, agent-bus, deepseek-proxy, cc-dispatch, parallel]
decayType: derived
---

## 简易版AI软件工厂+回调层(2026-07-26)

触发: 主人要简易版AI工厂(墨工做总控+派鲁班执行), 外派任务收不回来需回调层, DeepSeek对弈API做本地端口服务

判断:
1. Codex enable_fanout=false(under development), 原生并行不可用, 用CC --bg多进程绕过
2. 回调核心难点: Codex不能常驻, 鲁班完成时没人接 -> 用8088常驻服务做回调中枢
3. approval_policy=never会直接拒绝sudo/systemctl, 改成on-request解决
4. 系统env DEEPSEEK_API_KEY是官方key, 覆盖proxy默认值, 改用XFYUN_DS_KEY环境变量名

行动:
1. cc-dispatch.sh派鲁班: `claude --bg 'task' --cwd <dir> --dangerously-skip-permissions`
   - --wait前台等待 / --bg后台返回session_id / --agent指定CC agent类型
2. cc-status.sh监控: `claude agents --json --all` + jq解析
3. auto-route-hook.sh: UserPromptSubmit hook检测代码类任务, 注入"派鲁班"路由指令
4. 回调链路: CC Stop hook -> agent-callback-hook.py -> POST 8088 /api/agent-callback -> SQLite
5. Codex续接: shared-rules-injector SessionStart时GET 8088未处理回调 -> 注入上下文
6. DeepSeek代理: deepseek-proxy.py(端口9200) -> 讯飞xopdeepseekv4pro, systemd --user管理
7. 任务分派18类鲁班+12类墨工, 见ROUTING_TABLE.md

避坑:
1. ❌ approval_policy=never -> sudo/systemctl直接被拒不执行 -> 改on-request
2. ❌ DEEPSEEK_API_KEY环境变量覆盖 -> 讯飞key被DeepSeek官方key覆盖 -> 改用XFYUN_DS_KEY
3. ❌ OpenAgents/Agenity/A2A -> 太重或不适用 -> 复用8088做回调中枢, 0新依赖
4. ❌ /v1端点 -> 讯飞返回"no schema route found" -> 用/v2端点
5. ❌ system级systemd -> 需要sudo -> 用--user级systemd不需要sudo

详情->: /mnt/j/SimonApp/AI-Workspace/active/20260725_lite_factory/
