---
name: shared-thinking-stage-disambiguation-iron-rule
description: 思考阶段消歧铁律(防念经)——执行优先/直接做铁律仅适用于已决定动作后的输出阶段,thinking 阶段允许正常推理;禁止"直接做"口头禅循环
created: 2026-07-19
updated: 2026-07-19
status: active
source: user_directive
tags: [iron-rule, thinking, anti-loop, no-chatter, codex, claude-code, eight-agents]
decayType: invariant
---

## [思考阶段消歧] 防止 AI 在 thinking 里念"直接做"循环到死

- 触发: AI 在 thinking/reasoning 阶段反复输出"直接做""直接执行"相同短语,或命令超时(Exit 124)后重发同一超时命令
- 判断: 铁律 1/2"直接做"原意针对「已决定动作后的输出阶段」,被误读到 thinking 阶段 → 连思考都不敢有 → 念经式循环。非 CPI/非设置/非 WSL 问题,是 prompt 设计反噬
- 行动: 1.铁律 1/2 仅管输出阶段,thinking 允许正常推理 2.连续3次重复相同短语立即停报告主人 3.想发 tool call 直接发,不念"直接做"壮胆 4.命令超时=缩范围重试,不念经重发 5.WSL 全盘 find 超时→改 Everything(端口54322)
- 避坑: ❌ thinking 里念"直接做"5+次仍不发 tool call ❌ 命令超时重发同一命令
- 详情->: shared-thinking-discipline-iron-rule.md