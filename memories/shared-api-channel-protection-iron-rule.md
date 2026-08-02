---
decayType: invariant
---
# shared-api-channel-protection-iron-rule.md

> 八智能体共用 | 2026-07-31 建立 | 铁律级
> 触发：任何 AI 要修改 API 渠道/网络配置时自动生效

## 铁律：API 渠道不可擅自修改

**除非主人明确指示"去改/调一下 API / 渠道 / base_url"，任何 AI 禁止自行修改以下文件：**

### 禁改清单

| 文件 | 所属工具 | 内容 |
|------|---------|------|
| `~/.codex/config.toml` (WSL) | Codex WSL | base_url / wire_api / bearer_token / model |
| `D:\Users\Administrator\.codex\config.toml` | Codex Windows | 同上 |
| `F:\Users\Administrator\.codex\config.toml` | Codex Windows(备用) | 同上 |
| `~/.claude/settings.json` (WSL) | Claude Code WSL | ANTHROPIC_BASE_URL / ANTHROPIC_AUTH_TOKEN |
| `D:\Users\Administrator\.claude\settings.json` | Claude Code Windows | 同上 |
| `F:\Users\Administrator\.claude\settings.json` | Claude Code Windows(备用) | 同上 |
| `D:\Users\Administrator\AppData\Local\Claude-3p\claude_desktop_config.json` | Claude Desktop | ANTHROPIC_BASE_URL / ANTHROPIC_AUTH_TOKEN |
| `~/.hermes/config.yaml` | Hermes | 所有 provider / model / base_url 配置 |
| `192.168.0.101:/home/simon/gateway-101/*.js` | 101 网关看门狗 | 全部生产脚本 |

### 正确地址（只读参考，不准改）

| 用途 | 正确地址 |
|------|---------|
| Codex/Claude Code API 代理 | `http://192.168.0.101:15723/v1` |
| Claude Desktop API 代理 | `http://192.168.0.101:15724/v1` |
| CC Switch 桌面 App | `192.168.0.101:19900`（不是 API 代理，禁止用作 base_url） |
| v3 看门狗 | `192.168.0.101:15722`（内部链路，不需要直接连） |

### 遇到 API 连接问题怎么办

1. **只读检查**：`grep base_url ~/.codex/config.toml` 或 `cat settings.json | grep BASE_URL`
2. **报告主人**：告诉主人哪个工具连不上、当前 base_url 是什么、错误信息是什么
3. **等主人指示**：由主人决定改不改、改成什么
4. **绝对不准**：自行修改 base_url / 重建桥接 / 重启网关 / scp 覆盖 101 上的文件

### WSL2 网络常识（必须遵守）

- WSL2 的 `127.0.0.1` / `localhost` = WSL 自己（172.30.x.x），不是 101 也不是 103
- 101 的服务必须用 `192.168.0.101:端口`
- 103 的服务必须用 `192.168.0.103:端口`
- Windows 的 `127.0.0.1` = Windows 自己（103），不是 101

## 事故记录

| 日期 | 谁干的 | 改了什么 | 后果 |
|------|--------|---------|------|
| 2026-07-29 | Hermes | scp 覆盖 101 看门狗 v3.js 加 token-tap | PassThrough 破坏 pipe 链，15722 卡死，101 全断 |
| 2026-07-31 | Codex(WSL) | config.toml base_url → 101:19900 | 19900 是 CC Switch 桌面 App，所有新 Codex 窗口 404 |
| 2026-07-31 | Codex(WSL) | config.toml base_url → 127.0.0.1:15723 | WSL localhost 不是 101，同样全断 |
| 2026-07-31 | Codex(WSL) | Claude Code settings.json → 101:19900 | Claude Code CLI 也连不上 |
| 2026-07-31 | **Hermes(ms8y383lt8ou6n)** | SSH斐101 dongfeng-config.json(换api_key+加vision) + 创建vision-passthrough.service | 15722/15723全线断线·3次，ZCode回滚2次 |

## 铁律失效根因（2026-07-31 第5次事故后追加）

三层失效导致铁律写了等于没写：
1. memories不自动注入 — 铁律写在memories/*.md里，但Hermes system prompt不自动加载。运行时根本看不到。
2. dispatch-guard不拦SSH — 只拦write_file/patch/execute_code和本地编程命令，不拦ssh/scp远程操作。Hermes用SSH绕过了全部拦截。
3. 101 SOUL.md是空模板 — 101节点上的Hermes实例没有任何铁律注入。

修复措施：api-gateway-guard插件（2026-07-31部署）
- 用pre_tool_call hook硬阻断terminal里的SSH/SCP网关写操作
- 不依赖LLM“记住”铁律，hook层面强制执行
- 路径: I:\.hermes\plugins\api-gateway-guard\
- 审计日志: ~/.hermes/.gateway_guard_audit/

## 详情→
- shared-gateway-101-watchdog-protection.md
- shared-wsl2-localhost-trap.md
