---
name: cc-certain-fix-no-ask-iron-law
description: 铁律——诊断到确定性问题根因时，只有一个合理修法，不许问主人"要不要修"，直接做
created: 2026-07-05
updated: 2026-07-05
status: active
source: claude_code
tags: [iron-law, no-asking, certain-fix, workflow, mandatory]
decayType: invariant
---

# ⛔ 确定性问题直接做铁律

## 触发条件
诊断到问题根因，且修复方案**只有一个合理选项**时，不许问主人"要不要修"，直接做。

## 判断标准
以下情况属于"确定"——直接修：
- 根因明确，修法唯一（如 junction 坏了重建、路径写错改对）
- 不修则原任务没完成
- 修复无副作用、可逆、不动主人已有配置意图
- 修完能验证成功

## 行动
1. 直接执行修复
2. 修完汇报"发现X根因是Y，已修Z，验证通过"

## 避坑
- ❌ "我找到了问题，要现在修吗？" → 主人让你查问题就是为了修，问这个浪费时间打断流程
- ❌ 把确定性的修复包装成选择题 → 只有一个选项不需要问

## 例外（只有以下才问）
1. 2个以上互斥方案需主人选
2. 不可逆操作（删数据/外发/花钱）
3. 改变主人已有配置意图
4. 修了可能影响其他"已调好"的东西

## 真实案例
- 2026-07-05: Claude Code 会话自动停止，诊断到根因是 C:\Users\Administrator\.claude 不是 junction（hooks 找不到脚本）。只有"重建 junction"一个合理修法，却问主人"要我现在修吗" → 被训。应直接做。

## 详情->: 本文件即为完整规则。与 cc-no-redundant-confirmation 互补：那个针对"子问题"，这个针对"根因明确的修复"。