---
name: shared-conversation-compaction-log-iron-rule
description: 对话压缩铁律——每次对话压缩前在对话日志追加一段简短摘要,形成从头到脚复盘链,防任务做偏
created: 2026-07-11
updated: 2026-07-11
status: active
source: user_directive
tags: [iron-rule, conversation-compaction, task-log, anti-drift]
decayType: invariant
---

# 对话压缩铁律(2026-07-11 主人指令)

## 触发
每次对话被系统自动压缩(context compaction)/上下文摘要/长会话裁剪之前。

## 判断
主人 2026-07-11 22:00 原话:"每一轮对话做一次对话压缩,以此内容在对话日志上面记一笔,从头到脚可以看一次复盘,而不会每次都把任务做偏了"。

## 行动
压缩前在 `F:\Users\Administrator\Desktop\对话任务日志\对话任务日志_YYYYMMDD_HHMMSS.md` 末尾追加一段:
- 压缩时间
- 上一轮干了什么(≤3 条关键词)
- 接着干(1-2 条)
- 避坑(本轮踩过的)

每段 5-15 行,主人 30 秒看完。压缩后第一件事读最近一段接着干,不许从零重探。

## 防偏自检
写摘要前对照主人原始指令,跑偏就在摘要里写"偏到 X,纠回 Y"。
