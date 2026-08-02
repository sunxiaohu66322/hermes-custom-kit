---
name: shared-parallel-subagent-iron-rule
description: "并行派发铁律——Codex/Claude Code内部尽量多派sub-agent并行加速，CLI/Desktop/ACP/Ubuntu VM通用"
created: 2026-07-14
updated: 2026-07-14
status: active
source: user_directive
tags: [iron-rule, parallel, sub-agent, dispatch, codex, claude-code, platform-agnostic]
decayType: invariant
---

# 并行派发铁律(2026-07-14 主人指令)

## 触发
任何在 Codex 或 Claude Code 内执行任务时——
不管跑在 CLI、Desktop、ACP，还是以后搬到 Ubuntu 虚拟机，一律适用。

## 判断
串行=浪费算力=慢。能并行的子任务必须拆开同时派 sub-agent，
不要一个跑完再派下一个。主线程只做"拆-派-整合-验证"。

## 行动

### 1. 默认并行(parallel-by-default)
- 互不依赖的子任务,**一次性全派出去**,不等上一个返回。
- 3个文件要改 → 3个 sub-agent 同时各改一个,不是排队。

### 2. 按写域拆分(disjoint-write-set)
- 每个 sub-agent 负责**不重叠**的文件/模块,避免并发写冲突。
- 只读探查(explorer)无写域限制,多多益善。

### 3. 探查并行(parallel-probe)
- 多个独立问题 → 同一回合派多个 explorer 同时问。
- 不等 A 答完再问 B。

### 4. 阻塞才等(wait-only-when-blocked)
- 只在"下一步必须用这个结果"时才 wait_agent。
- 否则趁 sub-agent 跑的时候,自己继续做不依赖它的工作。

### 5. 平台无关(platform-agnostic)
- sub-agent 机制跨平台:Windows CLI/Desktop/ACP/Linux(Ubuntu VM)都一样。
- 迁移到 Ubuntu 后,铁律不改,只是 spawn 路径/命令适配。
- 不要因为换平台就退化成串行。

### 6. 验证防虚报(verify-not-trust)
- sub-agent 自报"完成"不可信,必须独立验证产出。
- 代码改动要看 diff,采集结果要看输出,不许光听汇报。

## 避坑
- ❌ 一个 sub-agent 跑完才派下一个(串行浪费)
- ❌ 把紧耦合、强依赖的阻塞任务也派出去然后干等
- ❌ 多个 sub-agent 写同一批文件(冲突/互相覆盖)
- ❌ 迁到 Ubuntu VM 后忘了这条,退化成单线程
- ✅ 写域不重叠 + 并行派 + 回头整合 + 独立验证

## 与现有铁律关系
- 本铁律管**单智能体内部** sub-agent 并行(Codex自己派/Claude Code自己派)。
- `shared-multi-agent-execution-rule.md` 管**六智能体之间**路由(HM派CC派CD)。
- 两者互补:跨智能体路由 + 智能体内部并行,双层加速。

## 详情->: 2026-07-14 主人原话:"帮我写一个铁律在记忆里,就是在Codex Claude Code里面运行任务的时候,不管是CLI Desktop还是ACP,可能后期我还会把这些系统移到电脑中的乌班图虚拟系统里面去,也是一样适用,尽量多Agent分发任务并行加快速度"