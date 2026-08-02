---
name: cc-hermes-task-split-routing-20260719
description: "Hermes任务拆分+按能力派单—鲁班墨工同机103文件互通,能力画像已落config,交接模板已建,decompose源码路由待需时加"
created: 2026-07-19
updated: 2026-07-19
status: active
source: claude_code
tags: [hermes, routing, task-split, agent-capabilities, handoff, kanban, decompose]
decayType: decision
---

## Hermes 任务拆分 + 按能力派单（2026-07-19 主人定）

### 关键现状纠正（之前搞错）
**鲁班就在 103 的 WSL 里**，WSL 直接挂载 103 所有 Windows 盘（/mnt/c~j 全挂载），能直接读写紫鸟文件。**不存在"鲁班够不着 103 文件"问题**——9126 白名单是给远程机器用的，鲁班在本机用 /mnt。鲁班和墨工**都在 103，文件系统完全互通**，差异只在工具链（Linux vs Windows）和擅长（代码 vs 执行）。

### Hermes 已有的分解机制（不要重造）
- `auxiliary.triage_specifier`（provider:auto）—— 任务分诊细化成 spec
- `auxiliary.kanban_decomposer`（provider:auto）—— 分解成子任务图，按 description 路由到 specialist profiles
- `kanban.auto_decompose: true` —— 自动分解已开
- 缺口：decomposer 路由用"profiles"，不知道鲁班/墨工物理位置和文件访问能力

### 已落地（2026-07-19）
1. **config.yaml 加 agent_capabilities 段**：鲁班(103-WSL,代码/脚本/架构/逆向,linux)+墨工(103-Windows,执行/patch/测试/部署,windows)+shared_filesystem:true。不含current_load(YAGNI,获取要轮询不准)。
2. **交接文件模板**：`I:\.hermes\templates\handoff-template.md`，基于紫鸟两份交接文件结构（背景/已做/待做/路径/避坑/接口/能力画像/六智能体同步）。
3. HermesGateway 重启生效。

### 暂未做（YAGNI，等第二个混合任务）
- decompose 源码路由加能力画像查询（kanban_decompose.py）—— 改 Hermes 源码风险高，现有"主人显式拆+交接文件"模式已验证可行，等真需要自动路由时再加。

### 派单规则（能力画像驱动）
| 子任务类型 | 派给 | 理由 |
|-----------|------|------|
| 纯代码/脚本（不依赖运行环境）| 鲁班 | 擅长代码 |
| Windows GUI/Windows工具 | 墨工 | Windows工具链 |
| Linux工具链(asar解包/grep/awk)| 鲁班 | Linux工具链 |
| patch+重启+实测验证 | 墨工 | 执行擅长 |
| 文件在103双方都能访问的混合 | 拆：鲁班写代码+墨工执行 | 同机文件互通无慢循环 |

### 紫鸟任务最优拆法（实测）
鲁班写 patch_renderer.py/analyze_network.py/block_ziniao_telemetry.ps1（落D:\SimonApp\security\ziniao-crack\），墨工跑+重启紫鸟+实测+断网落地。同机文件互通，无慢循环。

### DeepSeek 通道故障（本方案未过对抗审查）
- 东风二号 deepseek-v4-pro: 403 无权访问国产模型001分组(key失效)
- 讯飞v2直连 xopdeepseekv4pro: 403(key需HMAC签名)
- v3 model_map 无 xopdeepseekv4pro(需加映射)
- 本方案自审(鲁班CC=GLM-5.2),待修通道后补审

### 相关
- [[cc-hermes-link-repartition-20260718]] 链路归位(鲁班墨工都在103)
- [[deepseek-adversary-v3-xfyun]] deepseek对弈通道(讯飞xopdeepseekv4pro纯Bearer)
- 方案文档: H:\handoff-docs\Hermes智能路由_任务拆分派单方案_20260719.md
