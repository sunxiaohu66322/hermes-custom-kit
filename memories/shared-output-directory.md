---
name: shared-output-directory
description: "Codex/Hermes/Claude Code 输出文件统一存放规则 — Y盘共享目录"
created: 2026-06-11
updated: 2026-06-11
status: active
source: codex
tags: [output, directory, shared, y-drive, convention]
decayType: invariant
---

## 规则

所有 AI 助手（Codex、Claude Code、Hermes）产生的输出文件，统一存放到 **Y 盘共享目录**，不再存到项目本地 `outputs/` 或临时目录。

## 路径

```
Y:\ai-outputs\
```

## 原因

- Y 盘是共享盘，三个助手都能读写
- 避免文件散落在各项目目录
- 方便主人（Simon）统一查看所有 AI 产出

## 适用范围

- 生成的配置文件
- 方案文档 / spec
- 脚本 / 工具
- 分析报告
- 任何用户可见的产出文件

## 例外

- 项目源代码不存 Y 盘（正常走 git）
- 临时中间文件可用项目本地 `work/` 目录
