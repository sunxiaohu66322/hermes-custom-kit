---
name: cc-switch-failover-fix
description: CC Switch故障转移修复全过程+架构真相:cc-switch.exe绑不上15721(被WSL适配器占),codex链路走WSL适配器+v3看门狗,不归cc-switch管
created: 2026-07-17
updated: 2026-07-18
status: active
source: claude_code
tags: [cc-switch, failover, xfyun, codex, architecture, bug-fix]
decayType: decision
---

# CC Switch + Codex 架构真相（2026-07-18 最终版）

## 核心架构（务必记住，别再搞混）

Windows 工作站上 **codex 的讯飞链路有两条，但只有一条能用**：

### 链路A（真正在用，稳定）— WSL 适配器+v3看门狗
```
Codex Desktop (config.toml: base_url=127.0.0.1:15721/v1, wire_api=responses)
  → 15721 WSL适配器 ccswitch-adapter-proxy.js (PID 184, systemd active+enabled)
  → 做responses→anthropic messages协议转换
  → 15722 v3看门狗 dongfeng1-adapter-proxy-v3.js (PID 183)
  → 死磕讯飞5.2 (xopglm52), 不切5.1, 抢占重连400次×1秒
  → 讯飞 /anthropic/v1/messages
```
**这条链给 WSL 里 + Windows 端的 codex 都用**。v3看门狗代码注释明确:"主人要求WSL CC必须用xopglm52,不切fallback,5.1会给错误回答"。

### 链路B（死了）— cc-switch.exe
cc-switch.exe 启动时**绑不上15721端口**（被链路A的WSL适配器先占）：
```
cc-switch日志: ✗ 恢复claude/codex代理接管状态失败: 地址绑定失败 os error 10048
```
**cc-switch.exe的本地代理完全失效**。它的DB配置(claude/codex/claude-desktop app的provider)全是空转,改了也没用。

## 2026-07-17~18 我搞砸的过程（教训）
1. 主人说"cc-switch故障转移一调就出错",我诊断为claude app failover没开(auto_failover=0)——这部分诊断对
2. 给cc-switch三app对齐讯飞5.2主力+5.1兜底,改DB+settings.json
3. 给codex app配讯飞provider时用了**wire_api="responses"** → 讯飞v2无/responses路径 → 403熔断"所有供应商已熔断"
4. 正解是**wire_api="chat"**(7-12备份能用的配置),让codex发chat协议,讯飞v2才认
5. 改DB过程中WSL2跨NTFS写SQLite触发disk I/O error,**把DB搞malformed** → cc-switch切换全挂
6. 用7-14干净备份重建+删东风+三app对齐讯飞(wire_api=chat)修复
7. **但最终发现:cc-switch.exe根本绑不上15721,所有DB改动对codex毫无影响** ← 白折腾

## 关键事实
- **cc-switch.exe 不做协议转换,只透传**。讯飞v2只支持/v2/chat/completions,讯飞/anthropic只支持anthropic messages。codex的responses协议只有WSL适配器能转。
- **wire_api字段是写给codex客户端config.toml的**,控制codex自己发什么协议:chat→/chat/completions(讯飞v2认),responses→/responses(讯飞不认)
- **讯飞key**: 294559db4392132eafb839c4aa0512b2:ZDM4NmU5NmYxODAwNGE0NmM5MTU5MmYy (appid:secret)
- **讯飞端点**: /v2(openai兼容), /anthropic(anthropic兼容)
- **v3看门狗config**: /home/simon/dongfeng-config.json (primary=xopglm52, fallback=xopglm52, listen 15722)
- **v3代码**: /home/simon/dongfeng1-adapter-proxy-v3.js (245行, requestWithGrabRetry死磕primary不切)

## 最终状态(2026-07-18)
主人决定退回单主力+手动切换:
- cc-switch.exe停掉+关开机自启(settings.json launchOnStartup=false)
- codex走WSL适配器+v3看门狗(单讯飞5.2主力,死磕重试不切模型)
- cc-switch.db已用7-14备份重建,三app配讯飞5.2/5.1/deepseek+failover开,但实际不生效(cc-switch绑不上端口)
- 15721/15722归WSL适配器独占

## 教训
1. **改cc-switch.db前先确认cc-switch.exe是否在跑+能否停**——它锁着-wal/-shm,WSL2跨NTFS写必disk I/O error
2. **WSL2不能直接调Windows二进制**(cmd/powershell Exec format error),停Windows进程要主人手动
3. **codex的讯飞链路不归cc-switch管**,别在cc-switch.db里给codex配讯飞provider
4. **v3看门狗日志是判断codex链路真假的唯一铁证**(grep OK/GRAB/ALL_FAIL)
5. 讯飞平台忙时v3会重试20-30次才成功,表现为codex卡顿,不是配置问题

相关: [[xfyun-provider-info]] [[cc-v3-watchdog-codex]] [[cc-wsl-adapter-v3-grab-reconnect]]
