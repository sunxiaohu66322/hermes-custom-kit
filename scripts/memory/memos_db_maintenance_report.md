# memos.db 维护报告

> 维护时间: 2026-06-28
> 数据库: `I:\.hermes\memos-plugin\data\memos.db`
> 备份快照: `I:\.hermes\snapshots\20260628_020010_step1_before` (已备份,可放心操作)
> 操作类型: L3 policies 空洞扫描 (只读) + VACUUM 优化 (写)
> 本次未 DELETE 任何数据,只 SELECT + VACUUM。

---

## 第一部分:L3 policies 扫描结果

### 表结构摘要

`policies` 表是 L3 归纳层,字段较多,核心字段:
- `id` (TEXT, 主键)
- `trigger` (TEXT, 触发条件)
- `procedure` (TEXT, 执行步骤)
- `verification` / `boundary` / `status` / `experience_type` / `confidence` 等元数据
- 表声明为 `STRICT` 模式

完整建表 SQL 见 `l3_gc_dryrun_report.md`。

### 统计

| 项目 | 数量 |
|------|------|
| 总条数 | **196** |
| 删除候选 | **56** |
| 保留 | **140** |
| 空洞率 | **28.6%** |

### 删除候选列表 (56 条)

> 空洞判定规则: trigger 过短(<10字符) / procedure 过短(<20字符) / 含空洞词("测试""这只是""项目要求的""类似需求"等) / trigger=procedure 完全复读 / 高度重复

| id | trigger 摘要 | procedure 摘要 | 删除理由 |
|----|------------|--------------|---------|
| po_85tgtsfwt84r | 当处理相关需求时 | 继续使用这种方法：https://github.com/tinyhumansai/openhuman  这个项目前段时间... | trigger过短(8字符) |
| po_8kvdjevmajbw | 当处理类似需求时 | 项目要求的，这只是之前的测试 | trigger过短(8字符); procedure过短(14字符); 含空洞词'测试' |
| po_dc2pyv43bnbg | 当处理相关需求时 | 继续使用这种方法：这个对话，主任务是自动化的引刀 RPA 项目，但是先把这个回传机制写出来。 promise 把任务派发... | trigger过短(8字符) |
| po_dr7hfbbwe96m | 当用户要求写好代时 | 继续使用这种方法：Session: 20260526_055650_27b64c 接续一下这个任务，看一下是什么任务状态... | trigger过短(9字符) |
| po_ec8d4mqcje42 | 当处理类似需求时 | 那种高推理性的模型，所以提示词你要下点功夫 | trigger过短(8字符); 含空洞词'类似需求' |
| po_g1jrn0ptdgyv | 当用户要求写.p时 | 在 C 盘 | trigger过短(9字符); procedure过短(5字符) |
| po_ggsee5yvv9nb | 当用户要求写好代时 | 继续使用这种方法：Session: 20260526_055650_27b64c 接续一下这个任务，看一下是什么任务状态... | trigger过短(9字符) |
| po_hm_023ba67d4cbd3548165e9c60 | When test-driven-development skill is relevant | # 测试驱动开发（TDD）  ## 概述  先写测试。看它失败。写最少的代码让它通过。  **核心原则：** 如果你没有... | 含空洞词'测试' |
| po_hm_08199bdf3cb43d96c7260d9b | When github-code-review skill is relevant | # GitHub Code Review  Perform code reviews on local changes ... | 含空洞词'TODO' |
| po_hm_0b61f9c18b420f1132dda13f | When requesting-code-review skill is relevant | # 请求代码审查  派遣 superpowers:code-reviewer 子代理来在问题扩散之前发现它们。审查者获得... | 含空洞词'测试' |
| po_hm_11fc11429fa8c2266c9d03d3 | When asset-archive skill is relevant | # 资产归档技能  将已完成的技能/项目/改造成果归档到资产管理器(http://192.168.0.194:8090)... | 含空洞词'测试' |
| po_hm_1d3895aa6fd239bd38310568 | When dispatching-parallel-agents skill is relevant | # 并行分派智能体  ## 概述  你将任务委派给具有隔离上下文的专用智能体。通过精心设计它们的指令和上下文，确保它们专... | 含空洞词'测试' |
| po_hm_247e8d3b0205f0ca368787c2 | When chinese-commit-conventions skill is relevant | # 中文 Git 提交规范  ## 1. Conventional Commits 中文适配  基于 Conventio... | 含空洞词'测试' |
| po_hm_47cdcd6657bb6d2b4193197c | When research-first skill is relevant | > **2026-05-12 v1.0 创建**：解决Hermes发散性不足的核心问题——"不搜先做"和"局部贪心"。强... | 含空洞词'测试' |
| po_hm_51ce787ef4ef8bff7d3dcca9 | claude -p "任务描述" --mcp-config ~/.hermes/phoenix/mcp-config.j... | > **2026-05-15 V11 修复已落地**：两个P0 bug已修复。**Bug 1**：Guard pool/... | 含空洞词'测试' |
| po_hm_52f6cd273086008ded8baf34 | - User wants to set up a modded Minecraft server from a serv... | # Minecraft Modpack Server Setup  ## When to use - User want... | trigger与procedure高度重复 |
| po_hm_53082571d7a4e0074709a3fc | When chinese-code-review skill is relevant | # 中文代码审查规范  ## 概述  国内团队做 Code Review 常遇到两个极端：要么过度客气导致关键问题被放过... | 含空洞词'测试' |
| po_hm_59d4d68db6c988bc228b7664 | ``` | # Python Debugger (pdb + debugpy)  ## Overview  Three tools,... | trigger过短(3字符) |
| po_hm_61f23f0ff8294e8f4f419af0 | When receiving-code-review skill is relevant | # 接收代码审查  ## 概述  代码审查需要的是技术评估，不是情绪表演。  **核心原则：** 先验证再实施。先提问再... | 含空洞词'测试' |
| po_hm_6877800f184645c4cb09684c | - 用户提到Windows截图/图片路径（如 `G:\xxx.png`, `C:\Users\xxx.jpg`） - 用... | # Windows Vision — 跨节点图片读取  ## 触发条件 - 用户提到Windows截图/图片路径（如 `... | 含空洞词'测试'; trigger与procedure高度重复 |
| po_hm_69316460207d12742b0a6c36 | When task-closure-guard skill is relevant | # 任务闭环守卫 v2  ## 核心原则  1. **用户提出的问题 = 立刻解决**，不能拖 2. **解决完后不是立... | 含空洞词'todo' |
| po_hm_6bf0c6b51c5087c02f487530 | When wine-windows-apps skill is relevant | # Wine Windows 应用部署  在1号Linux节点上通过Wine运行Windows GUI应用的标准化流程。... | 含空洞词'测试' |
| po_hm_6dc1a4fdfce4885b4fb05ec4 | - Bulleted triggers - "Don't use for:" counter-triggers | # Authoring Hermes-Agent Skills (in-repo)  ## Overview  Ther... | trigger与procedure高度重复 |
| po_hm_7665ddf52774d4236d05d725 | ``` delegate_task(   goal="搜索抖店违规修复的所有相关代码",   toolsets=["te... | # Agent类型路由策略  ## 背景 Claude Code定义了5种Agent类型（Sankalp逆向发现），每种... | trigger与procedure高度重复 |
| po_hm_7922331a7db8c320f5f6fc3e | When mcp-closedresource-fix skill is relevant | # MCP ClosedResourceError 自动重连修复  ## 问题根因  Hermes MCP客户端的 `_... | 含空洞词'测试' |
| po_hm_7f372fd932d20c32aa5e7ccb | When subagent-driven-development skill is relevant | # Subagent-Driven Development  ## Overview  Execute implemen... | 含空洞词'todo' |
| po_hm_828252e1bcfd80bb7b36b63c | When systematic-debugging skill is relevant | # 系统化调试  ## 概述  随意修复既浪费时间又会引入新 bug。草率的补丁只会掩盖深层问题。  **核心原则：**... | 含空洞词'测试' |
| po_hm_83179e7306c8b0c5227e8f74 | When executing-plans skill is relevant | # 执行计划  ## 概述  加载计划，批判性审查，执行所有任务，完成后报告。  **开始时宣布：** "我正在使用 e... | 含空洞词'测试' |
| po_hm_851cebbcd67c6141b37ec41a | When linux-project-setup skill is relevant | # Linux项目安装技能  在1号Linux节点(192.168.0.194)安装Python项目/工具的标准流程。 ... | 含空洞词'测试' |
| po_hm_94ef8247b0b0a0df03de20d6 | When writing-plans skill is relevant | # 编写计划  ## 概述  编写全面的实现计划，假设工程师对我们的代码库零上下文，且品味存疑。记录他们需要知道的一切：... | 含空洞词'测试' |
| po_hm_97c87cb617324a189330a5cf | When finishing-a-development-branch skill is relevant | # 完成开发分支  ## 概述  通过提供清晰的选项并执行所选工作流来引导开发工作的收尾。  **核心原则：** 验证测... | 含空洞词'测试' |
| po_hm_a69d4e06b057bc0f98410a75 | When subagent-driven-development skill is relevant | # 子智能体驱动开发  通过为每个任务分派一个全新的子智能体来执行计划，每个任务完成后进行两阶段审查：先审查规格合规性，... | 含空洞词'测试' |
| po_hm_adc083569c6950ed4c9a9c2f | When doubao-ask skill is relevant | # 豆包问答技能 v3.0  ## ⛔ 豆包发送铁律（最高优先级！）  **用户发的抖音分享内容，必须原封不动全部发给豆... | 含空洞词'测试' |
| po_hm_b61b4e6b2db5f777a7be099b | When chinese-git-workflow skill is relevant | # 国内 Git 工作流规范  ## 概述  国内团队用 Git 经常踩的坑：GitHub 访问不稳定、CI/CD 方案... | 含空洞词'测试' |
| po_hm_b730d71950c158626f3738a7 | When yingdao-knowledge-base skill is relevant | # 影刀RPA知识库  ## 概述  影刀RPA重新启用（2026-05-17决策）。原因：AI控制浏览器准确率低、速度... | 含空洞词'示例' |
| po_hm_b8a3ebf51eb788e4e11433ff | When mcp-builder skill is relevant | # MCP 服务器构建  系统化设计、实现、测试和部署 Model Context Protocol 服务器的方法论。 ... | 含空洞词'测试' |
| po_hm_cf1230f9b8f0b41c1228562b | When using-git-worktrees skill is relevant | # 使用 Git 工作树  ## 概述  Git 工作树创建共享同一仓库的隔离工作区，允许同时在多个分支上工作而无需切换... | 含空洞词'测试' |
| po_hm_dc1380e02f9a96257e4d00f8 | - User says "play pokemon", "start pokemon", "pokemon game" ... | # Pokemon Player  Play Pokemon games via headless emulation ... | trigger与procedure高度重复 |
| po_hm_dd6309479f540b44932e9a28 | When database-viewer skill is relevant | # 数据库Web查看器  主人要"看到数据库里面的内容进行校验"时，启动Web查看器。  ## ⛔ 核心铁律：面向人 v... | 含空洞词'测试' |
| po_hm_e0eecfb6ffa85cb0a8a48937 | When verification-before-completion skill is relevant | # 完成前验证  ## 概述  在没有验证的情况下宣称工作完成，这不是高效，而是不诚实。  **核心原则：** 始终用证... | 含空洞词'测试' |
| po_hm_e2add5543f7dbdc3495c2aa6 | When user-communication-style skill is relevant | # 主人沟通风格指南  ## 核心原则：说人话  主人明确表示过："你那个什么方案我都不知道是什么意思"。不要用抽象的方... | 含空洞词'测试' |
| po_hm_e3354b2b9745f72037bc754a | When mogong skill is relevant | # 墨工(Mogong) — Aider外挂系统 v1.0  墨工是Hermes的重度代码执行智能体，将代码任务路由给A... | 含空洞词'测试' |
| po_hm_ec922dcd392c66503408348b | ``` | # 鸿蒙系统全面自检  对鸿蒙1号(Linux)、3号(Windows)、Phoenix、知识库、MCP工具链进行结构化... | trigger过短(3字符); 含空洞词'测试' |
| po_hm_ef11fcee45b27ae0ddf83b37 | When using-superpowers skill is relevant | <SUBAGENT-STOP> 如果你是作为子智能体被分派来执行特定任务的，跳过此技能。 </SUBAGENT-STOP... | 含空洞词'这只是' |
| po_hm_efe298638c763d4164aed940 | When task-template skill is relevant | # 五段式任务模板  ## 背景 主人（商家，非技术背景）通过自然语言下达任务，Hermes主脑理解后分发给鲁班(Cla... | 含空洞词'示例' |
| po_hm_f0340c9faa5719ceb1a65e15 | When chinese-documentation skill is relevant | # 中文技术文档写作规范  ## 概述  中文技术文档最常见的问题不是内容不够，而是**读起来别扭**——中英文挤在一起... | 含空洞词'示例' |
| po_hm_f2c03e32f8d55f598dbd626b | - User wants to generate music/songs from text descriptions ... | # HeartMuLa - Open-Source Music Generation  ## Overview Hear... | trigger与procedure高度重复 |
| po_hm_f71708bbb95cb4cfb2fc382e | When writing-skills skill is relevant | # 编写技能  ## 概述  **编写技能就是将测试驱动开发应用于流程文档。**  **个人技能存放在智能体特定的目录中... | 含空洞词'测试' |
| po_hm_fae9afd45bd00634e805e44a | When brainstorming skill is relevant | # 头脑风暴：将想法转化为设计  通过自然的协作对话，帮助将想法转化为完整的设计和规格说明。  首先了解当前项目的上下文... | 含空洞词'这只是' |
| po_hm_fdbe09c22bd451e2351c6066 | When deepseek-adversary skill is relevant | # DeepSeek 对弈引擎 v3 — 5模式场景化路由  ## 核心升级（v3）  v3从v2进化，解决了DeepS... | 含空洞词'测试' |
| po_jy4krhpq00y6 | 当处理类似需求时 | 项目要求的，这只是之前的测试 | trigger过短(8字符); procedure过短(14字符); 含空洞词'测试' |
| po_ke14ss7zecsj | 当处理相关需求时 | 继续使用这种方法：Windows PowerShell 版权所有 (C) Microsoft Corporation。保... | trigger过短(8字符) |
| po_n9xb4546jd1r | 当处理类似需求时 | 指这个项目，是指这个项目的运行情况 | trigger过短(8字符); procedure过短(17字符); 含空洞词'类似需求' |
| po_rh484p2r525c | 当用户要求写影刀时 | 好，信息够了。现在回答你的三个问题：       1. 影刀破解属于哪个域？       影刀破解目前在任务库里没有独立... | trigger过短(9字符) |
| po_t0y6dmb9cqpd | 当处理相关需求时 | http://192.168.0.101:9122/ 这个端口带的任务数，项目前端表现已经是不错了。file:///C:... | trigger过短(8字符) |
| po_xmq7efwrp25y | 当处理相关需求时 | Session: 20260525_224438_7465f8   现在我有了完整的图景。让我回答用户的核心问题：   ... | trigger过短(8字符) |

### 保留列表

共 **140** 条保留。完整列表见 `l3_gc_dryrun_report.md` 第 4 节。
保留条目主要是各类 skill 的触发描述 (如 "When xxx skill is relevant") 和少数业务策略,trigger 字段长度充足且无空洞词。

### 空洞类型分布 (人工归类)

| 空洞类型 | 大致数量 |
|---------|---------|
| trigger 过短 ("当处理相关需求时" 等) | ~14 条 |
| 含 "测试" 字样 (skill 文档被误归纳为 policy) | ~28 条 |
| trigger 与 procedure 高度重复 | ~6 条 |
| procedure 极短或无意义 | ~5 条 |
| 含 "类似需求" "这只是" "示例" 等 | ~3 条 |

**核心问题**: 大量 skill 的 README 文档被 Hermes daemon 误归纳成 policy (po_hm_ 开头),trigger 是 "When xxx skill is relevant",procedure 是 skill 文档全文。这些不该出现在 L3 policies 表里。

---

## 第二部分:VACUUM 优化结果

### 端口检查

- 检查目标: `127.0.0.1:18800` (Memos 服务端口)
- 结果: **空闲** (Memos 服务未运行,可安全 VACUUM)

### VACUUM 前后大小对比

| 阶段 | 大小 (字节) | 大小 (MB) |
|------|------------|----------|
| VACUUM 前 | 121,303,040 | 115.68 MB |
| VACUUM 后 | 108,101,632 | 103.09 MB |
| **回收空间** | **13,201,408** | **12.59 MB** |

- 回收率: **10.9%**
- 状态: **成功**
- VACUUM 会重建整个数据库文件,同时优化 traces (5733 条) 和 policies (196 条) 两张表

### VACUUM 执行细节

- 切换 `journal_mode=DELETE` (VACUUM 要求非 WAL 模式)
- 执行 `VACUUM` 重建文件
- 期间数据库独占,完成后释放

---

## 总结

| 项目 | 结果 |
|------|------|
| 扫描 policies 总数 | 196 条 |
| 建议删除 (空洞) | 56 条 (28.6%) |
| 保留 | 140 条 |
| VACUUM 前大小 | 115.68 MB |
| VACUUM 后大小 | 103.09 MB |
| VACUUM 回收 | **12.59 MB (10.9%)** |
| 数据删除 | 0 (本任务不 DELETE) |
| VACUUM 状态 | 成功 |

### 后续建议

1. **L3 policies 清理**: 56 条空洞条目已列入删除候选,但本任务未执行 DELETE。建议主人确认后另起任务清理。
2. **Memos daemon 归纳质量**: 大量 skill 文档被误归纳为 policy,建议排查 Memos daemon 的归纳逻辑 (po_hm_ 前缀的条目特别多)。
3. **VACUUM 定期化**: 本次回收 12.59 MB,建议每月或大量 DELETE 后跑一次 VACUUM。

---

## 相关文件

- 扫描脚本: `I:\.hermes\scripts\memory\l3_scan.py`
- VACUUM 脚本: `I:\.hermes\scripts\memory\vacuum_db.py`
- 扫描详细报告: `I:\.hermes\scripts\memory\l3_gc_dryrun_report.md`
- 本汇总报告: `I:\.hermes\scripts\memory\memos_db_maintenance_report.md`
- 备份快照: `I:\.hermes\snapshots\20260628_020010_step1_before`
