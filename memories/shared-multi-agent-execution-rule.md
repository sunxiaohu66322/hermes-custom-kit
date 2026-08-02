---
name: shared-multi-agent-execution-rule
description: 多Agent并行执行铁律——多用sub-agent/sessions_spawn并行加速
created: 2026-07-08
updated: 2026-07-08
status: active
source: user_directive
tags: [iron-rule, multi-agent, parallel, dispatch, sub-agent]
decayType: invariant
---

# 多Agent并行执行铁律（2026-07-08 主人指令）

## 触发
任何需要执行任务时（特别是有前后阶段、可拆分的复杂任务）。

## 判断
能拆成并行的部分必须并行，能委托给其他智能体的就委托，不要自己串行做完。

## 行动

### 角色分工
| 角色 | 谁 | 什么时候用 |
|------|-----|-----------|
| 前期规划商量 | Deepseek | 第一步讨论方案、技术评估 |
| 代码实施 | 鲁班(CC) | 写/改/调试代码 |
| 调度中枢 | 小龙虾(OC) | 拆任务、派活、验证、汇报 |
| 其他 agent | HM/ZCode/TRaE/CD | 按六智能体铁律共治 |
| 并行计算 | sub-agent(sessions_spawn) | 可拆分的子任务并行跑 |

### 强制
1. **前期规划** → 先找Deepseek商量方案
2. **代码实施** → 派给鲁班(CC)
3. **能并行就并行** → 多个sub-agent同时跑，不要排队
4. **验证防虚报** → sub-agent自报不可信，必须独立验证

### 懒刀规则覆盖
这条优先级高于懒刀规则的"一行搞定"判断。
只要能拆出并行子任务，就用sub-agent。

详情->: 主人2026-07-08 19:19直接指令  +  shared-five-agents-iron-rule.md
