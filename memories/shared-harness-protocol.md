---
name: shared-harness-protocol
description: 跨平台统一Harness协议——给AI建立企业制度（分工/流程/验收/续接），适配Hermes/Claude Code/Codex三平台
created: 2026-07-31
updated: 2026-07-31
status: active
tags: [harness, protocol, cross-platform, iron-law]
---

# 统一Harness协议（跨平台）

> 灵感来源：抖音"harness"概念视频 + Anthropic March 2026 harness设计论文
> 核心思想：给AI建立"企业制度"——分工、流程、验收标准、上下文续接
> 目标：让AI从"推一下动一下"变成"自主连续工作N轮，产出达标"

## 一、问题

AI用不好不是因为笨，是因为没有"制度"：
1. **没有验收标准** → AI做到"差不多"就停了
2. **没有评估闭环** → 做完不检查，烂活混过去
3. **上下文断裂** → 换个子AI从零开始，前功尽弃

## 二、协议——`.harness/` 目录

每个Harness项目根目录必须有 `.harness/` 目录：

```
project-root/
├── .harness/
│   ├── spec.md              ← 规划者产出：产品规格+功能清单
│   ├── acceptance.md        ← 可量化验收清单（启动前必须存在！）
│   ├── handoff.md           ← 上下文交接文档（每轮结束更新）
│   ├── state.json           ← 当前状态机
│   └── iterations/
│       ├── 001/
│       │   ├── build.md     ← 执行者：本轮做了什么
│       │   ├── eval.md      ← 评估者：打分+问题清单
│       │   └── score.json   ← 量化分数
│       ├── 002/
│       └── ...
```

## 三、三角色

| 角色 | 职责 | 输入 | 输出 | 完成条件 |
|------|------|------|------|----------|
| **规划者(Planner)** | 理解需求→拆功能→写spec+acceptance | 用户一句话需求 | spec.md, acceptance.md | 两个文件存在且通过自检 |
| **执行者(Builder)** | 读spec→实现→写build.md→提交 | spec.md, acceptance.md, (eval.md if迭代) | 代码 + build.md | 代码能跑 + build.md存在 |
| **评估者(Evaluator)** | 读acceptance→逐项测试→写eval.md+score | acceptance.md, 代码 | eval.md, score.json | 所有维度有分数 |

**铁律：三角色不共享上下文，只通过文件交接。**

## 四、验收标准前置铁律

> **没有acceptance.md，不许开始执行。**

acceptance.md格式：
```markdown
# 验收清单

## 维度1: 功能完整性 (权重30%)
- [ ] 用户能注册登录
- [ ] 数据能增删改查
- [ ] 每个按钮都有实际功能
通过条件：全部✅

## 维度2: 界面设计 (权重25%)
- [ ] 非AI-slop审美（不用默认蓝紫渐变）
- [ ] 响应式适配手机
- [ ] 至少3个交互动效
通过条件：≥2个✅

## 维度3: 代码质量 (权重20%)
- [ ] 无console.error
- [ ] 核心函数有错误处理
- [ ] 文件结构清晰
通过条件：全部✅

## 维度4: 性能 (权重15%)
- [ ] 首屏加载<3秒
- [ ] 无明显卡顿
通过条件：全部✅

## 维度5: 原创性 (权重10%)
- [ ] 不是模板套壳
- [ ] 有至少1个独特功能
通过条件：≥1个✅

## 通过分数线
总分 ≥ 7.0/10 通过
```

## 五、状态机

```
init → planning → building → evaluating → [score>=阈值] → done
                                           [score<阈值] → fixing → re-evaluating
                                           [连续2轮无提升] → escalate(人工介入)
```

state.json格式：
```json
{
  "phase": "evaluating",
  "iteration": 2,
  "max_iterations": 10,
  "pass_threshold": 7.0,
  "score_history": [{"iter": 1, "score": 4.2}, {"iter": 2, "score": 5.8}],
  "plateau_detected": false,
  "created_at": "2026-07-31T23:00:00Z",
  "updated_at": "2026-07-31T23:30:00Z"
}
```

## 六、上下文续接铁律

> **每轮执行者结束前必须写handoff.md，新轮执行者先读handoff.md。**

handoff.md格式：
```markdown
# Handoff — Iteration N

## 已完成
- [具体功能/文件列表]

## 当前状态
- 代码能否运行：是/否
- 测试通过：X/Y

## 未完成
- [差什么]

## 关键决策
- [技术选择及原因]

## 下一轮该做什么
1. [具体任务]
2. [具体任务]

## 避坑
- [踩过的坑]
```

## 七、三平台适配映射

| 协议要素 | Hermes | Claude Code | Codex |
|---------|--------|-------------|-------|
| 规划者 | PM角色(delegate_task orchestrator) | gan-planner agent | 墨工(写spec.md) |
| 执行者 | developer_main(delegate_task leaf) | gan-generator agent | 鲁班(cc-dispatch.sh) |
| 评估者 | reviewer角色升级(delegate_task leaf只读) | gan-evaluator agent | harness-eval.sh |
| 状态机 | kanban status字段 | gan-build.md循环 | state.json + cc-monitor |
| 上下文续接 | delegate_task context参数传handoff路径 | Task prompt写"先读handoff.md" | cc-dispatch任务描述追加handoff路径 |
| 迭代上限 | 2轮(快速) | 15轮(深度) | 5轮(平衡) |
| 并行 | delegate_task 6并行 | 多Task工具 | 多cc-dispatch |

## 八、平台适配原则

1. **不新造系统**——在现有software-factory/GAN-harness/lite-factory上加器官
2. **文件交接是核心**——`.harness/`目录格式统一
3. **评估器必须独立**——评估者跟执行者不能是同一个agent实例
4. **验收前置是硬门控**——没有acceptance.md整个流程不启动
5. **handoff.md是续接命脉**——每轮必写，新轮必读

## 九、自动判定铁律（禁止依赖唤醒词）

### 铁律：Agent 收到任务后，必须先自行判定任务类型，再决定是否启动 Harness。

**禁止**要求用户说"harness"/"软件工厂"等唤醒词才启动。Agent 必须根据任务本身的特征自动判定。

### 判定规则（命中任一即走 Harness）

**AUTO-GO — 自动启动 Harness 的条件（满足 ≥2 条）：**
1. 任务是"从零构建"（greenfield），目标产出是一个完整可交付物（网站/应用/系统/工具/平台/页面）
2. 涉及多个组件（前端+后端、多页面、多模块、多功能点）
3. 预期工作量 >5 个子任务（Agent 自行预估）
4. 用户要求"AI 自己做完"/"不要一步一步问"/"一口气搞定"
5. 产出需要验收（有明确的"做完了"标准，不是开放式的探索）

**AUTO-SKIP — 不走 Harness 的条件（命中任一即跳过）：**
1. 修 bug / 修配置 / 跑脚本 / 单文件修改 / 纯调研 / 查文件 / 改文案
2. 对已有项目做小增量改动（加一个按钮、改一个接口、调一个参数）
3. 运维操作（部署/安装/重启/清理/迁移）
4. 数据处理 / 批量操作（采集/转换/分析/导出）
5. 问答型任务（解释概念/对比方案/给出建议）
6. 预期工作量 ≤3 个子任务

### 判定流程

```
Agent 收到任务
  → 评估 6 个 AUTO-GO 条件，计数命中数
  → 评估 6 个 AUTO-SKIP 条件，计数命中数
  → GO命中≥2 且 SKIP命中<2 → 自动启动 Harness（创建 .harness/ 目录）
  → SKIP命中≥2 或 GO命中<2 → 走常规流程（直接做，不建 .harness/）
  → 边界模糊（GO=1, SKIP=1）→ Agent 自主判断，默认走常规流程（轻量优先）
```

### 三平台落地方式

| 平台 | 自动判定位置 | 判定后动作 |
|------|-------------|-----------|
| Hermes | software-factory trigger 逻辑（Agent 自行评估） | GO → 创建 .harness/ + 走 eval 状态机；SKIP → 常规 delegate |
| Claude Code | gan-build.md Phase 0 前加自动评估段 | GO → 创建 gan-harness/ + 走三角色循环；SKIP → 直接用 Task tool 做 |
| Codex | auto-route.sh 检测任务特征（不仅仅是 code 关键词） | GO → harness-init.sh + 走评估闭环；SKIP → 常规 cc-dispatch |

### 禁止事项
- ❌ 禁止要求用户说出唤醒词才启动
- ❌ 禁止在 SKILL.md / agent.md 里把 trigger 写成"用户说 XXX 时触发"
- ❌ 禁止把判定责任推给用户（"你确定要走 harness 吗？"）
- ✅ Agent 自行判定，自行启动，做完再汇报

## 十、验证清单

- [ ] `.harness/` 目录能在三平台创建
- [ ] acceptance.md 能被三平台读取和验证
- [ ] handoff.md 能跨轮次传递上下文
- [ ] 评估器能独立运行并产出score.json
- [ ] state.json 能正确跟踪迭代历史
- [ ] 不达标时能自动进入fixing阶段
- [ ] plateau检测能触发escalation


## 十一、铁律同步要求

本协议的自动判定逻辑已写入以下位置，三平台必须保持一致：
- Hermes: `software-factory/SKILL.md` trigger 段
- Claude Code: `gan-build.md` Pre-Phase 段
- Codex: `auto-route.sh` AUTO-JUDGE 段

**任何对判定逻辑的修改，必须同步更新以上三个位置。禁止只改一处。**


## 十二、关联铁律

- **技能自动触发铁律** (`shared-skill-auto-trigger-iron-rule.md`)：所有技能自动触发，禁止唤醒词。与 Harness 协议正交——Harness 判定"要不要走完整流程"，技能自动触发判定"用哪些技能执行"。
