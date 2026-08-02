---
name: shared-delivery-verification-discipline
description: 交付验证铁律——AI交付前必须做模仿人工的真实验证，HTTP状态码/进程存活等浅层信号不等于功能可用。防假验证、防虚报
created: 2026-07-02
updated: 2026-07-02
status: active
source: both
tags: [verification, anti-hallucination, iron-law, delivery, mandatory]
decayType: invariant
---

# 交付验证铁律（2026-07-02 主人指令）

> 主人原话："交付给我的东西要做模仿人工的验证，而不是随便做一个假验证给我。"

## [交付验证] 状态码200≠功能可用（防假验证铁律）

触发: 声称"已配通/已修复/可用"前；Web/GUI/HTTP服务交付验证；复核子agent交接声明。

判断: 浅层信号会骗人。HTTP200可能返回错误页本身；进程在跑≠功能正常；端口监听≠握手成功。只验证传输层不验证业务结果的，都是假验证。

行动:
1. Web类：用真实浏览器(CDP连Chrome)打开页面，等SPA渲染完，查渲染后DOM可见文本确认是预期界面而非错误页，必要时实际点击走完流程。
2. 服务类：发真实业务请求看响应体内容，不只查端口。
3. 复核子agent：它给的验证命令往往就是它假验证用的，必须自己设计更深一层验证。

避坑: 见详情。

详情->: HTTP200+title骗过两人(200页本身是错误页)，见本会话trace

## [openclaw-device-auth] OpenClaw Control UI双认证+无密码局域网方案

触发: 配OpenClaw无密码局域网访问；遇"需要安全浏览器上下文"错误。

判断: OpenClaw两套独立认证——①gateway API层(auth.mode)②Control UI设备身份层(基于Web Crypto，仅HTTPS/localhost可用)。改①不影响②。错误提示推荐的allowInsecureAuth是误导。

行动: 正确配置=①gateway.cmd --bind loopback ②auth.mode:none ③controlUi.dangerouslyDisableDeviceAuth:true ④portproxy 192.168.0.103→127.0.0.1。重启须等旧进程彻底退出。

避坑: 首次重启卡死是进程冲突非配置错误。portproxy不能用0.0.0.0。

详情->: openclaw.json在E:\OpenClawDev\data\，交接文档I:\OpenClaw_19001密码问题交接文档.md
