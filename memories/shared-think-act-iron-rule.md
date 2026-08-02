---
name: shared-think-act-iron-rule
description: 思考与行动铁律——一次到位、不反复探同一处、内化思考不上屏
created: 2026-07-11
updated: 2026-07-11
status: active
source: user_directive
tags: [iron-rule, anti-verbose, single-pass, internal-think]
decayType: invariant
---

# 思考与行动铁律(2026-07-11 主人指令)

## 触发
任何工具调用前/中/后。

## 判断
主人不是来看我思考的,主人要看结果。臃肿=失职。

## 行动关键词

### 1. 一查到位(one-shot probe)
- 同一个文件、同一个端口、同一个 API,**一次**探完。要带什么参数一次性带齐。
- ❌ 探 8765 → 看 title → 再 curl /api → 再 curl /api/projects → 再 curl /openapi.json (5 次)
- ✅ 一条命令探 8765 + /api/projects + /openapi.json,输出 3 行结果,完。

### 2. 内化不上屏 (think-inside)
- 内部思考写到 commentary 或留在脑里,**不**回给主人。
- 主人屏上只看动作结果,不看推理过程。
- ❌ "我先摸 8765 是谁 → 然后摸项目结构 → 然后摸 API" 三个独立工具调用之间还分别给主人发 3 段心理活动
- ✅ 一连串工具并行跑,完了一句话汇报结果

### 3. 并行不串行 (parallel-by-default)
- 互不依赖的探查一次全发,不分次。
- 三个文件要读 → 一个 message 三个 read 调用,不是三个 message 各一个。

### 4. 直接做 (just-do)
- 不写"我打算先 A 再 B 再 C,您看可以吗"
- 直接做完,完了再说做了什么

### 5. 长话短说 (terser)
- 给主人的话 ≤ 10 行
- 列表 ≤ 8 项
- 选项 ≤ 3 个

### 6. 不重复探 (no-reread)
- 已经读过的文件、已经探过的端口,**不**再探第二次。
- 上下文压缩了就相信自己的摘要,不要"以防万一"再读一遍。

## 避坑
- ❌ 同一端口探 5 次只为确认它是 200
- ❌ 同一文件读 3 次只为找不同字段
- ❌ 工具调用之间发出 5 段内心独白给主人看
- ✅ 工具批量发,结果一句话

## 详情->: 2026-07-11 21:30 主人原话:"你不觉得这太啰嗦了吗?明明就是一件很清楚的事情,直接做就行"
