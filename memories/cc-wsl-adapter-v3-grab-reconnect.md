---
name: cc-wsl-adapter-v3-grab-reconnect
description: "WSL讯飞适配器v3-Anthropic直通+2秒固定高频抢占重连,解决503/TCP断线不重连,systemd托管,Windows也可用"
metadata: 
  node_type: memory
  created: 2026-07-17
  updated: 2026-07-17
  status: active
  source: claude_code
  tags: 
    - wsl
    - adapter
    - xfyun
    - grab-reconnect
    - 503
    - retry
    - systemd
    - watchdog
  originSessionId: 596668aa-338a-44cf-8801-789227214e12
decayType: decision
---

## 解决什么痛点

主人WSL Claude Code用讯飞一号xopglm52,平台并发高时频繁断线:
- 503 The system is busy(平台busy,用的人多被挤下来)
- TCP直接断开(connect_timeout,不是503,"水管被拔"式断线)
- Claude Code内置重试: 指数退避(1s→2s→4s→...→28s递增),attempt 10次放弃,**间隔改不了固定2秒**(硬编码)
- cc-switch重试间隔也硬编码改不了
- 官方bug #74514: 503后3分钟session永久停转,无恢复

主人手动解法: 看到断线→Ctrl C→回车发个字→重复几次挤进队列。"谁试得多谁挤进去"。

## v3核心思路(主人比喻: 水管断了猛怼回总管)

代理层在Claude Code外面,2秒固定间隔高频抢占(不退避),绕过Claude Code的指数退避。
Claude Code发1次请求给v3,v3内部抢占N次,Claude Code不知道中间重试几次。

## 文件位置

- v3代码: `/home/simon/dongfeng1-adapter-proxy-v3.js`(WSL)
- v3备份: `~/dongfeng1-adapter-proxy.js.bak.v2.*`(v2),`.bak.v1`
- config: `/home/simon/dongfeng-config.json`
- systemd: `/etc/systemd/system/dongfeng1-adapter-v3.service`
- 日志: `~/dongfeng1-adapter-v3.log`
- Windows存档: `F:\Users\Administrator\.claude\jobs\596668aa\tmp\v3-archive\`(代码+config+service)

## v3架构

```
Claude Code(WSL/Windows) → v3适配器(15722) → 讯飞一号 maas-coding-api.cn-huabei-1.xf-yun.com/anthropic/v1/messages
```

- **Anthropic直通零转换**: 讯飞/anthropic/v1/messages原生兼容Anthropic SSE
- **端点路径关键坑**: 必须是完整 `/anthropic/v1/messages`。`new URL('/v1/messages', base)`会因绝对路径覆盖掉/anthropic → 404 no schema route。修复: `UPSTREAM_BASE_URL.replace(/\/$/,'') + '/v1/messages'`
- **模型映射21条**: glm-5.2→xopglm52, claude-*→xopglm52等
- **抢占重试**: 固定GRAB_RETRY_MS(2000ms)不退避, GRAB_RETRY_COUNT=200次(≈6.7分钟窗口)
- **断流检测**: SSE 45秒无字节=水管断开,触发重发
- **智能判定 isForceDisconnect()**: 401/403无权→放弃; 503/5xx/429/TCP_ERR/timeout→抢占重试; 400过载类→抢占,真400→放弃
- **监听0.0.0.0**: 让Windows也能通过WSL IP(172.30.x.x)连v3
- **日志铁律**: 所有重试/断流/抢占写文件+控制台

## ⚠ connect_timeout致命bug修复(2026-07-17)

症状: v3长驻跑一段时间后大量 `connect_timeout`(attempt 32+每次15秒超时),但同一时刻curl/node简版直连讯飞却622ms返回200。
**根因: Node.js默认keep-alive连接复用** — 讯飞keep-alive了一个半开/坏连接,v3复用它就卡死15秒timeout。
**修复(makeUpstreamRequest的options里加2行)**:
```js
headers: { ..., 'Connection': 'close' },  // 强制每次新连接
agent: false,  // 禁用Agent连接池复用
```
修复后3次请求全HTTP200,第1次抢占就成功(0.7-3秒),connect_timeout消失。
**这是v3能用的关键修复,没这2行v3会持续timeout假死。**

## ⚠ 空响应malformed致命bug修复(2026-07-17 04:00)

症状: WSL CC新开对话报 `API Error: empty or malformed response (HTTP 200)`。v3日志显示 `[OK] status=200` 成功了,但Claude Code收到空body。
**根因: makeUpstreamRequest里 `res.on('data', ...)` 监听首字节** — 一旦监听data,Node流进入flowing模式,body被消费掉。等requestWithGrabRetry返回res给下游pipe时,body已被读空 → 空响应。
**修复(makeUpstreamRequest成功路径)**: 成功(2xx)时**不监听data事件**,只设fbTimer,流保持paused模式,下游pipe/读取能拿到完整body。错误路径才读body判断错误类型。
```js
// 错误(会消费流):
res.on('data', () => { firstByte = true; clearTimeout(fbTimer); });
if (res.statusCode < 300) { resolve({res}); }

// 正确(流保持paused):
if (res.statusCode < 300) { settled=true; clearTimeout(fbTimer); resolve({res}); }
// 错误路径才: res.on('data', c=>chunks.push(c))
```
另: 非流式响应用 `upstream.pipe(res)` 透传(透传上游status+headers),不手动读body。
**这是v3最严重bug,没修复前所有非流式请求(Claude Code大量内部请求)都收空响应,WSL CC根本无法对话。**

## config (dongfeng-config.json)

```json
{
  "api_key": "294559db4392132eafb839c4aa0512b2:ZDM4NmU5NmYxODAwNGE0NmM5MTU5MmYy",
  "base_url": "https://maas-coding-api.cn-huabei-1.xf-yun.com/anthropic",
  "primary_model": "xopglm52",
  "fallback_model": "xopglm51",
  "listen_port": 15722,
  "grab_retry_count": 200,
  "grab_retry_ms": 2000,
  "stream_idle_timeout_ms": 45000,
  "connect_timeout_ms": 15000,
  "first_byte_timeout_ms": 15000,
  "max_stream_resend": 5
}
```

## systemd service (dongfeng1-adapter-v3.service)

```ini
[Unit]
Description=Dongfeng1 Adapter v3 - Xfyun Direct + Grab Reconnect
After=network.target
[Service]
Type=simple
User=simon
ExecStart=/usr/bin/node /home/simon/dongfeng1-adapter-proxy-v3.js
Restart=always
RestartSec=3
Environment=NODE_ENV=production
[Install]
WantedBy=multi-user.target
```

**systemd就是v3的哨兵** — Restart=always崩了自动重启,开机自启。**不需要再单独做Python看门狗**(吸收记忆里4个翻车教训: Python看门狗和systemd抢进程→死循环反复重启)。

## 实测结果(2026-07-17)

- v3打通讯飞: 端点修复后第1次/第2次抢占成功返回200
- 总请求14,成功8,**最终失败0**(所有请求最终都抢占成功)
- 抢占重试885次挡住了885次断线
- 手动测试请求555ms第1次就成功
- 直连讯飞TCP 33ms可达(平台服务器正常,断线是并发挤占)

## 切换/管理命令

```bash
# 重启v3
wsl -e bash -lc 'sudo systemctl restart dongfeng1-adapter-v3'
# 状态
wsl -e bash -lc 'systemctl is-active dongfeng1-adapter-v3; curl -s http://127.0.0.1:15722/health'
# 实时日志
wsl -e bash -lc 'tail -f ~/dongfeng1-adapter-v3.log'
# stats统计
wsl -e bash -lc 'curl -s http://127.0.0.1:15722/stats'
# 回滚v2(应急)
wsl -e bash -lc 'sudo systemctl stop dongfeng1-adapter-v3; sudo systemctl start dongfeng1-adapter'
```

## Windows Claude Code用v3

Windows可通过WSL IP连v3。WSL IP查: `wsl -e bash -lc 'hostname -I'`(如172.30.193.219)。
WindowsCC settings.json改 `ANTHROPIC_BASE_URL: http://172.30.193.219:15722` 即可用v3的2秒固定抢占。
注: WSL IP重启WSL会变,需用wsl hostname固定或端口转发。

## agents模式(多session)

v3天然支持多session: 所有session请求都走15722一个端口,v3对每个请求独立抢占。
working里3个/30个任务,网络请求都过同一个v3,**不需要切进对话**——管道层同时守护所有对话。
任务进度监督(轮流交替)是上层Hermes督工的事,不归v3。

## 计费实测(进行中)

- 基准: 2026-07-17 02:15, 讯飞官网已用550次(5小时)
- v3跑5分钟: total=9 success=7 grab_retries=125
- 判定: 官网涨幅≈success数→503不计费安全; ≈total+retries→按请求计费要改
- 待主人确认官网次数

## Codex限制

Codex用 wire_api=responses,讯飞无responses端点(/anthropic/v1/responses→301跳oneapi→404)。
**Codex不能用v3**,必须经cc-switch做格式转换。cc-switch codex行已开auto_failover_enabled=1。
要做responses版v3适配器才能给Codex 2秒固定抢占(选项B,未做)。

## 相关记忆

- [[cc-wsl-adapter-v2-xfyun-direct]] v2前身(已被v3替换,v2 base_url被改回东风二号致坏)
- [[cc-codex-loop-guard]] 之前看门狗翻车教训(和systemd抢进程)
- [[cc-wsl-ai-factory-dual-track]] WSL双轨部署
