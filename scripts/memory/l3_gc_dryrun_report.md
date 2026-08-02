# L3 policies 空洞扫描报告 (dry-run, 只读)

> 本报告由 l3_scan.py 自动生成,仅 SELECT 未 DELETE。

## 1. 表结构

```sql
CREATE TABLE policies (
  id                       TEXT    PRIMARY KEY,
  owner_agent_kind         TEXT    NOT NULL DEFAULT 'unknown',
  owner_profile_id         TEXT    NOT NULL DEFAULT 'default',
  owner_workspace_id       TEXT,
  title                    TEXT    NOT NULL,
  trigger                  TEXT    NOT NULL,
  procedure                TEXT    NOT NULL,
  verification             TEXT    NOT NULL,
  boundary                 TEXT    NOT NULL,
  support                  INTEGER NOT NULL DEFAULT 0,
  gain                     REAL    NOT NULL DEFAULT 0,
  status                   TEXT    NOT NULL CHECK (status IN ('candidate','active','archived')) DEFAULT 'candidate',
  experience_type          TEXT    NOT NULL DEFAULT 'success_pattern'
                                  CHECK (experience_type IN ('success_pattern','repair_validated','failure_avoidance','repair_instruction','preference','verifier_feedback','procedural')),
  evidence_polarity        TEXT    NOT NULL DEFAULT 'positive'
                                  CHECK (evidence_polarity IN ('positive','negative','neutral','mixed')),
  salience                 REAL    NOT NULL DEFAULT 0,
  confidence               REAL    NOT NULL DEFAULT 0.5,
  source_episodes_json     TEXT    NOT NULL DEFAULT '[]' CHECK (json_valid(source_episodes_json)),
  source_feedback_ids_json TEXT    NOT NULL DEFAULT '[]' CHECK (json_valid(source_feedback_ids_json)),
  source_trace_ids_json    TEXT    NOT NULL DEFAULT '[]' CHECK (json_valid(source_trace_ids_json)),
  induced_by               TEXT    NOT NULL DEFAULT '',
  decision_guidance_json   TEXT    NOT NULL DEFAULT '{"preference":[],"antiPattern":[]}'
                                   CHECK (json_valid(decision_guidance_json)),
  verifier_meta_json       TEXT    NOT NULL DEFAULT 'null' CHECK (json_valid(verifier_meta_json)),
  skill_eligible           INTEGER NOT NULL DEFAULT 1 CHECK (skill_eligible IN (0,1)),
  vec                      BLOB,
  created_at               INTEGER NOT NULL,
  updated_at               INTEGER NOT NULL,
  share_scope              TEXT    DEFAULT 'private',
  share_target             TEXT,
  shared_at                INTEGER,
  edited_at                INTEGER
) STRICT
```

列名: id, owner_agent_kind, owner_profile_id, owner_workspace_id, title, trigger, procedure, verification, boundary, support, gain, status, experience_type, evidence_polarity, salience, confidence, source_episodes_json, source_feedback_ids_json, source_trace_ids_json, induced_by, decision_guidance_json, verifier_meta_json, skill_eligible, vec, created_at, updated_at, share_scope, share_target, shared_at, edited_at

## 2. 统计

- 总条数: **196**
- 删除候选: **56**
- 保留: **140**
- 空洞率: **28.6%**

## 3. 删除候选列表

| id | trigger 摘要 | procedure 摘要 | 删除理由 |
|----|------------|--------------|---------|
| po_85tgtsfwt84r | 当处理相关需求时 | 继续使用这种方法：https://github.com/tinyhumansai/openhuman  这个项目前段时间... | trigger过短(8字符) |
| po_8kvdjevmajbw | 当处理类似需求时 | 项目要求的，这只是之前的测试 | trigger过短(8字符); procedure过短(14字符); 含空洞词'测试' |
| po_dc2pyv43bnbg | 当处理相关需求时 | 继续使用这种方法：这个对话，主任务是自动化的引刀 RPA 项目，但是先把这个回传机制写出来。 promise 把任务派发... | trigger过短(8字符) |
| po_dr7hfbbwe96m | 当用户要求写好代时 | 继续使用这种方法：Session: 20260526_055650_27b64c 接续一下这个任务，看一下是什么任务状态... | trigger过短(9字符) |
| po_ec8d4mqcje42 | 当处理类似需求时 | 那种高推理性模型，所以提示词你要下点功夫 | trigger过短(8字符); 含空洞词'类似需求' |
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

## 4. 保留列表

| id | trigger 摘要 |
|----|------------|
| po_029d081j2d5p | 当用户要求实现搜索算法时 |
| po_033sfcdj14vp | 当用户要求操作。智时 |
| po_4f15a5p45jry | 当用户要求实现搜索算法时 |
| po_fgyg2ksbq7es | 当用户要求操作。智时 |
| po_hm_00712aa3e581a438373c0792 | When architecture-diagram skill is relevant |
| po_hm_021c9c90b7e465560d48c00a | When himalaya skill is relevant |
| po_hm_034d271554e6cb5d7073098e | When context-rot-guard skill is relevant |
| po_hm_06e0660622d4396e1df81445 | When sysarchive skill is relevant |
| po_hm_070f3505fc54cf9cd6ad71f9 | When douyin-chat-analyzer skill is relevant |
| po_hm_071d1e5bc6224fdf4d96987b | When grpo-rl-training skill is relevant |
| po_hm_073f8b31f4a17abf65182245 | When mcporter skill is relevant |
| po_hm_0b896038a534d64a1716474e | When hap-agent-panel skill is relevant |
| po_hm_0f90b348bdb314d07c3e19e1 | When codex skill is relevant |
| po_hm_0fe35a04c0bd0935c76871ec | When ideation skill is relevant |
| po_hm_1145bdfa3da2783a9a3a184f | When windows-python-service skill is relevant |
| po_hm_126697c3f2f976236ac1e6b4 | When task-closure-guard skill is relevant |
| po_hm_13ca39182ae342703b20c222 | When gguf-quantization skill is relevant |
| po_hm_18499ea79bf453b9e972e6b9 | When llama-cpp skill is relevant |
| po_hm_1882bdec02a487812a7910a7 | When research-paper-writing skill is relevant |
| po_hm_1a0c5a7c8bebf52f491aa74b | When airtable skill is relevant |
| po_hm_1c95ca8ab2a6e621c2c0a5f2 | When songwriting-and-ai-music skill is relevant |
| po_hm_1d0a9b1cd1b52943313c731e | When llm-wiki skill is relevant |
| po_hm_1d10a8b41091a007f3778b3e | When design-md skill is relevant |
| po_hm_1d332969f62c7fb610ca056d | When nano-pdf skill is relevant |
| po_hm_1f090a85e14fdf06118138e9 | When findmy skill is relevant |
| po_hm_1f7e2ca6b4a6084cfd188c31 | When spotify skill is relevant |
| po_hm_201f2c4483c43015e3fce74b | When manim-video skill is relevant |
| po_hm_22c75103939165135824e367 | When ascii-video skill is relevant |
| po_hm_236705f1bec4339a2aa11267 | When find-nearby skill is relevant |
| po_hm_313d00d40f72e83dd71d5a40 | When systematic-debugging skill is relevant |
| po_hm_31d41f27bc65194d11ab1788 | When writing-plans skill is relevant |
| po_hm_336ad9211ee8501231e460f8 | When dogfood skill is relevant |
| po_hm_349cf37601368425223b4177 | When skills-manage skill is relevant |
| po_hm_34d7ec60c979140111d535a9 | When doudian-knowledge-base skill is relevant |
| po_hm_36ffab5f5e35bde2f30762aa | When imessage skill is relevant |
| po_hm_3c4deb70408e49e8e33eefec | When touchdesigner-mcp skill is relevant |
| po_hm_3c5e4d1c51539b96341fa417 | When claude-design skill is relevant |
| po_hm_3ff42b11c8cc2478cdb0cc07 | When spike skill is relevant |
| po_hm_421632ebfe449563bcd4fa05 | When baoyu-infographic skill is relevant |
| po_hm_44a3d54cc91b36c2b89ccc6d | When clip skill is relevant |
| po_hm_48515aec0353c3a8db51b9a6 | When doudian-shop-collect skill is relevant |
| po_hm_4cebc4e3e85f699254ca5d88 | When deepseek-course-correct skill is relevant |
| po_hm_4f0d81aff9ea974c6697ce90 | When requesting-code-review skill is relevant |
| po_hm_509db396865994a61ba692d3 | When luban-hermes-memory-bridge skill is relevant |
| po_hm_537d3ed41f4f7c6bba302504 | WORKFLOW_ID=<workflow_id_or_filename> curl -s -X POST \   -H... |
| po_hm_54a7963d6340beabdda98065 | When captcha-alert skill is relevant |
| po_hm_574db0f6683c52fee0564bcc | When github-issues skill is relevant |
| po_hm_5f3de98819fc1a72de6f8891 | When github-pr-workflow skill is relevant |
| po_hm_6013e48d2b80ae94b7fcf8da | When webhook-subscriptions skill is relevant |
| po_hm_6229f280da9742a3f0fc123f | When ocr-and-documents skill is relevant |
| po_hm_64d63cfbfcd4b999a5b650e0 | When luban-compute-system skill is relevant |
| po_hm_65fbfebd121d1c12e2ea024c | When doudian skill is relevant |
| po_hm_67c65c8ff2430d69af050363 | When plan skill is relevant |
| po_hm_7041b3bdaac7c922ff9f96bf | When linear skill is relevant |
| po_hm_74995759d49caaf8a936e62e | When obliteratus skill is relevant |
| po_hm_74e3f13f9bd30faa492b0909 | When sketch skill is relevant |
| po_hm_76b4c22d3f311329db6fc9cd | When humanizer skill is relevant |
| po_hm_784be059e888f901b86c6c28 | When stable-diffusion-image-generation skill is relevant |
| po_hm_7b8f4d377abb435ecfef46dd | When notion skill is relevant |
| po_hm_812cb0fb891a2d74f0a54d1b | When test-driven-development skill is relevant |
| po_hm_839eaaabc1eb20f63c160d67 | When huggingface-hub skill is relevant |
| po_hm_83d056c618f929d0f0a9fba9 | When openhue skill is relevant |
| po_hm_88f6cf56f663153e5e134493 | When maps skill is relevant |
| po_hm_8b816ea603bab16d5c8044f1 | When xurl skill is relevant |
| po_hm_8be2c5e7c3ab5fb5b012ba3d | When windows-remote-ops skill is relevant |
| po_hm_8c995d19ed4fbfe18e373c49 | When godmode skill is relevant |
| po_hm_8e635e7a979659c43158ac4f | When guidance skill is relevant |
| po_hm_8f782dbabf1983e32ffe7890 | When info-radar skill is relevant |
| po_hm_901d700534b75d67967bdc8a | When yuanbao skill is relevant |
| po_hm_92ab4f4e7cdfd9621d853ada | When xitter skill is relevant |
| po_hm_93d1095847e6a4f00185e526 | When hermes-agent skill is relevant |
| po_hm_9462a39c38fda160b32cd91d | When ascii-art skill is relevant |
| po_hm_94ac1db15e7110a69a77bbac | When modal-serverless-gpu skill is relevant |
| po_hm_970eca144d07a2e792d8a094 | When songsee skill is relevant |
| po_hm_992cbabcabf15647d0eb0bd8 | When session-archive skill is relevant |
| po_hm_9c05a180d8eaccc762edff5a | When apple-reminders skill is relevant |
| po_hm_9c5416ed610eae710ab2a501 | When workflow-runner skill is relevant |
| po_hm_9dc0371d68a1424c412ac79c | When doudian-browser-manager skill is relevant |
| po_hm_9eb3aa9eb8d52aa78429cfd5 | When llm-wiki skill is relevant |
| po_hm_9fa7e96f3ed17d64d15cb0a1 | When unsloth skill is relevant |
| po_hm_a215a6c1eb24fddfaf365bb7 | When whisper skill is relevant |
| po_hm_a559a6c9e3c563de0c3ac46d | When xiaozhu skill is relevant |
| po_hm_a9e91193472f4908f39e12cf | When douyin-one-click-pipeline skill is relevant |
| po_hm_aa5ddfe0964c32fc64e65d0e | When pixel-art skill is relevant |
| po_hm_ab143c1186c13684f9c05e68 | When progress-bridge skill is relevant |
| po_hm_abae4e8a4c75b19ac0fe3946 | When pytorch-fsdp skill is relevant |
| po_hm_adcde2417a06164c73b00f5c | When blog-knowledge-scanner skill is relevant |
| po_hm_af040c9e117d57d298a91e1d | When memory-steward skill is relevant |
| po_hm_b24068784b43026d4f0815d8 | When polymarket skill is relevant |
| po_hm_b2b915fd03b2975de30e06d8 | When blogwatcher skill is relevant |
| po_hm_b2d1da1dbafc0d5d798be904 | When p5js skill is relevant |
| po_hm_b38899c08c49602da0af6ae3 | When node-inspect-debugger skill is relevant |
| po_hm_b8508fc5bbe1020a3488b57a | When jupyter-live-kernel skill is relevant |
| po_hm_ba5d086f7ba4f4fd899439ff | When video-collection-classifier skill is relevant |
| po_hm_bc508c7db5ced498a42bbd77 | When dspy skill is relevant |
| po_hm_bd6d95c30a71dee4edc6a858 | When segment-anything-model skill is relevant |
| po_hm_be1b7f79f10576137f4e7d70 | When course-correct-system skill is relevant |
| po_hm_bf1c757c154c0ee901d871b8 | When qemu-vm skill is relevant |
| po_hm_c1c8543bbcfe888cf9827082 | When chrome-cdp-automation skill is relevant |
| po_hm_c21d732cfcb305ad655b501c | When peft-fine-tuning skill is relevant |
| po_hm_c27b548b93b054cf320b63f8 | When douyin-downloader skill is relevant |
| po_hm_c36dbaa815808c3b4ae1b62f | When outlines skill is relevant |
| po_hm_c3e4646bd655de5968c7ae50 | When wsl2-windows-bridge skill is relevant |
| po_hm_c806a100a63c724b2c137a57 | When baoyu-comic skill is relevant |
| po_hm_c87c72138e71e0c4b8e3d966 | When browserclaw-bridge skill is relevant |
| po_hm_c8ec0ab9b42f35f536f4c85c | When popular-web-designs skill is relevant |
| po_hm_c8ec37b7335f0c7b018b1e9f | When hermes-gateway-troubleshooting skill is relevant |
| po_hm_c97b318ccf667b6a4755a298 | When evaluating-llms-harness skill is relevant |
| po_hm_c9bb01a3c7e283bb577b705f | When apple-notes skill is relevant |
| po_hm_c9f4950ec3c97538b50c5303 | When weights-and-biases skill is relevant |
| po_hm_cb48f4f1b5e4d1cbc46a2f7b | When windows-junction-migration skill is relevant |
| po_hm_ce8a1ce0c1ff3333283d566d | When github-auth skill is relevant |
| po_hm_cf9cd041426b56fbd09ee111 | When debugging-hermes-tui-commands skill is relevant |
| po_hm_d065300d188662dc5c2bd107 | When obsidian skill is relevant |
| po_hm_d27ed7bb9e5f1ffbb032c2bd | When opencode skill is relevant |
| po_hm_d4f8769f3d94dbf97cefb75e | When hermes-asset-query skill is relevant |
| po_hm_d572c54e9a791e444ea7ec07 | When error-deep-memory skill is relevant |
| po_hm_db56c7b545ba9d7a0083eba9 | When powerpoint skill is relevant |
| po_hm_dc172f2cd61f41aa1b37397e | When upgrade-guard skill is relevant |
| po_hm_dc1a9140abdd02f09d387abe | When serving-llms-vllm skill is relevant |
| po_hm_dc6cbb797651c79f644a5e9b | When kanban-worker skill is relevant |
| po_hm_dcc071c25a3e0be59c85ce77 | When arxiv skill is relevant |
| po_hm_e714cfd3cfac219a21d9e692 | When excalidraw skill is relevant |
| po_hm_e84b0373c3d2326ca6cc8e0c | When claude-code skill is relevant |
| po_hm_e9516e4d7da438e014ffe653 | When audiocraft-audio-generation skill is relevant |
| po_hm_e96955a4cb68af1aec896401 | When pretext skill is relevant |
| po_hm_f28d6507113dfedc163c089b | When gif-search skill is relevant |
| po_hm_f2c37ee6aa9fb7bab735acb5 | When axolotl skill is relevant |
| po_hm_f476ac11cc126f8d4f62506a | When youtube-channel-monitor skill is relevant |
| po_hm_f5c555583be688845539c1ba | When google-workspace skill is relevant |
| po_hm_f5d3e508d32d5966147ebd6f | When native-mcp skill is relevant |
| po_hm_f5e92100fb2703bc29a1df5c | When codebase-inspection skill is relevant |
| po_hm_f9c5461930727debb85eeba1 | When fine-tuning-with-trl skill is relevant |
| po_hm_fa0f91be8c15b1ff807eeed0 | When comfyui skill is relevant |
| po_hm_fa5b884de31a0ea6b3e69efa | When kanban-orchestrator skill is relevant |
| po_hm_fdb5c0906aa925a19dc9dc0c | When windows-launcher skill is relevant |
| po_hm_fee8773554c30c3270cafe0e | When youtube-content skill is relevant |
| po_jvpfq6g06t9d | 当用户要求生成了两时 |
| po_jz766q0tcm7p | 当用户要求实现搜索算法时 |
| po_sykx5znc1s9h | 当用户要求实现搜索算法时 |

---
扫描完成时间: 见文件修改时间
