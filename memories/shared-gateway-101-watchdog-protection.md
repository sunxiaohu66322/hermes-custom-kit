---
decayType: invariant
---
# shared-gateway-101-watchdog-protection.md

> 同步: 八智能体共用 (HM/CC/CD/OC/ZCode/TRaE/WSL-CC/WSL-CD)
> 事件: 2026-07-29 Hermes 改坏 101 看门狗导致全链路卡死

## 事故

- 时间: 2026-07-29 02:18~07:28
- 操作者: Hermes
- 动作: 把 /mnt/j/SimonApp/AI-Workspace/_patch_target.js 用 scp 覆盖了 192.168.0.101:/home/simon/gateway-101/dongfeng1-adapter-proxy-v3.js
- 目的: 加 token 统计(token-tap)

## 链路

Hermes -> 15723(cc-switch) -> 15722(v3看门狗) -> 讯飞 maas-coding-api.cn-huabei-1.xf-yun.com

## 改坏了什么

在 upstream.pipe(res) 中间插入 PassThrough 拦截流统计 token:
- 流式: upstream.pipe(streamTap).pipe(res)
- 非流式: upstream.pipe(nsTap).pipe(res)

PassThrough 的 on(data) 累积 buffer 破坏了 backpressure/流式透传 -> 15722 进程卡死(HTTP 000) -> cc-switch ECONNREFUSED -> 101 整条链路断。

## 修复

- 回滚到 bak-20260729-retryafter 稳定版(14836字节,无token-tap)
- 端到端验证: 15722非流式/流式/15723 全通过
- 讯飞key(API_KEY_REDACTED)有效, 5.1和5.2都秒回,不是余额问题

## 铁律

192.168.0.101:/home/simon/gateway-101/ 下所有 .js 是生产链路核心,禁止任何AI用scp/覆盖方式直接替换。

如需加功能:
1. 在副本上改+本地跑通
2. 保留原版备份
3. 改完做端到端流式+非流式验证
4. 不破坏 upstream.pipe(res) 直通语义

retry-after 逻辑(尊重讯飞限流头)是合理优化,可单独加回,不碰pipe链即可。
