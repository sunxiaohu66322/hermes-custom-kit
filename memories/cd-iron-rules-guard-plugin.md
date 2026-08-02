---
name: cd-iron-rules-guard-plugin
description: Codex铁律执行不力根因分析+iron-rules-guard hook插件部署(2026-07-20);push模型自动注入铁律
created: 2026-07-20
updated: 2026-07-20
status: active
source: codex
tags: [iron-rule, hook, plugin, push-model, multi-agent, parallel, codex]
decayType: invariant
---

# 铁律执行不力根因+iron-rules-guard插件

## 症状
主人反馈：铁律写了多Agent分派但执行不好；WSL Codex反复弹审批选择框；4个MCP启动报警。

## 根因（三层）

### 第一层：技术限制
- `enable_fanout`(真正并行sub-agent)在Codex 0.144.6里仍是`under development=false`
- `multi_agent=true`已生效但只是允许sub-agent存在，不是真并行
- 当前只能在同一回合发多个tool call（底层排队但省wall-clock时间）
- **结论**：真并行要等Codex未来版本，当前用parallel tool calls做workaround

### 第二层：铁律无hook强制
- 铁律写在AGENTS.md/记忆库=文本约束，靠AI自觉
- 只有script-encoding-guard有hook拦截，其他铁律无强制机制
- **修法**：部署iron-rules-guard plugin，user_prompt_submit时按关键词push注入

### 第三层：铁律可执行性差
- 很多铁律是原则性描述（"能并行就并行"），无量化检测条件
- AI主观判断易退化成串行

## 部署内容

### iron-rules-guard plugin
- 路径: `/home/simon/.codex/plugins/marketplaces/local-repo/iron-rules-guard/`
- cache: `/home/simon/.codex/plugins/cache/local-repo/iron-rules-guard/1.0.0/`
- hook类型: `UserPromptSubmit`
- 触发: 检测关键词→注入对应铁律（反循环/并行派发/先搜再做/防虚报/执行优先）
- config.toml已注册`[plugins."iron-rules-guard@local-repo"] enabled=true`
- 首次启动需主人信任hook（trusted_hash机制）

### 同步修复的技术问题
1. approval_mode→approval_policy, sandbox_mode→sandbox_policy（0.144.6新字段名）
2. model-catalog.json加xopglm52 slug别名
3. baidu-netdisk-upload: Windows路径→WSL路径(/mnt/e/NodePackages/uv.exe + /mnt/d/...)
4. mcp-remote全局安装(npm install -g mcp-remote)
5. codegraph MCP配置加到WSL侧config.toml(之前只在Windows侧)

## 避坑
- `approval_mode`/`sandbox_mode`是旧字段名，0.144.6已废弃，用`approval_policy`/`sandbox_policy`
- WSL里不能直接执行Windows路径(E:\\...)，必须转/mnt/e/...
- codegraph serve --mcp在无.codegraph/目录的路径会直接退出
- doctor报base_url 404是GET探测，代理只接受POST，不是真错误
- enable_fanout=false意味着真并行sub-agent当前版本做不到

## 详情->
- 铁律全文: AGENTS.md核心铁律11条
- 并行派发铁律: shared-parallel-subagent-iron-rule.md
- 编码铁律hook(参考): script-encoding-guard plugin
- 六智能体同步: shared-five-agents-iron-rule.md

## codegraph 教训（2026-07-20）
不要在 /mnt/f/Users/Administrator（整个用户目录）跑 codegraph init，10000+文件 watchdog 超时被杀。
codegraph 应该在具体项目目录初始化，不是全局目录。
MCP 全局挂载 codegraph serve 会在没有 .codegraph/ 的目录启动失败。
解法：不全局挂载 codegraph MCP，按项目手动 init + serve。

## 完成清单（2026-07-20 20:35）
1. WSL config.toml: approval_policy/sandbox_policy + baidu-upload 路径修正 + codegraph 移除
2. Windows config.toml: 同上 + iron-rules-guard plugin 注册
3. model-catalog.json: 添加 xopglm52 slug
4. mcp-remote: 全局安装
5. iron-rules-guard plugin: WSL Codex + Windows Codex + CC 三处部署
6. TRaE: rules/iron-rules-guard.md 文本注入
7. OC/Hermes: SOUL.md 已有铁律，无需额外修改
8. 记忆胶囊 + INDEX.md 更新

## 2026-07-20 补充：codegraph 全局索引超时教训

codegraph init 在 /mnt/f/Users/Administrator（整个用户目录）跑索引，扫到 10000+ 文件时被 watchdog 杀掉（~60s 超时）。
**教训**：codegraph 只适合在**具体项目目录**初始化，不要在用户根目录或大盘目录跑。
**决策**：从 WSL 和 Windows 两侧 config.toml 移除 codegraph MCP 全局配置。需要时在具体项目目录手动 `codegraph init`，然后 `codegraph serve --mcp`。

## 六智能体同步状态（2026-07-20）

| 智能体 | iron-rules-guard | 方式 |
|--------|-------------------|------|
| Codex WSL | ✅ | plugin + hook |
| Codex Desktop | ✅ | plugin（需重启信任 hook） |
| Claude Code | ✅ | plugin（共享 local-repo marketplace symlink） |
| TRaE | ✅ | .trae/rules/iron-rules-guard.md |
| OpenClaw | ⚠️ | SOUL.md 已有铁律文本，无 plugin 机制 |
| Hermes | ⚠️ | SOUL.md 已有铁律文本，无 plugin 机制 |
| ZCode | ✅ | 共用 ~/.claude/ plugin（CC 引擎） |
