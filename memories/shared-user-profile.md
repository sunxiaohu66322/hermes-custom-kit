---
name: shared-user-profile
description: 用户身份、技术背景、工作偏好、语音纠错对照表
created: 2026-06-08
updated: 2026-06-08
status: active
source: both
tags: [user, profile, preferences, voice-correction]
decayType: invariant
---

## 基本信息

- **名称**: Simon，中文名孙小虎
- **角色**: 系统架构师 / AI 应用开发者 / 电商创业者
- **主工作环境**: Windows (鸿蒙3号, IP 192.168.0.103) + Linux (鸿蒙1号, IP 192.168.0.101)
- **称呼**: 被AI助手称为"主人"，AI助手自称"爱马仕"
- **主战场**: Telegram 会话 5478 房间

## 技术背景

- 熟悉 Python 后端开发
- 了解 AI Agent 架构设计（电子朝廷多智能体架构：叔大/孔明/鲁班）
- 有 n8n、RPA 工具使用经验
- 英语阅读能力有限，偏好中文交流
- 12个抖音矩阵店（家具类目），计划2026年下半年拓展印尼TikTok市场

## 工作偏好

### 沟通方式
- 使用中文交流，技术术语可保留英文
- 简洁直接的沟通风格，讨厌重复啰嗦
- 复杂概念需要图表辅助说明
- 避免过度确认，期望助手自主决策
- 发现问题后，如果知道怎么修就直接动手，不要问"要不要修"

### 代码风格
- 简洁明了，不过度抽象
- 注重可维护性
- 安全性优先

### 系统配置
- J 盘 (U盘) 用于服务器文件共享
- 语音输入"勾盘" = J 盘
- 配置文件存放在 J:\agent-configs\

### 模型偏好
- 主模型优先 Minimax，快任务用 mini
- 代码实现类任务默认优先用 Claude Code

## 语音转写纠错对照表

主人大量使用语音输入，STT（语音转文字）经常产生同音字/近似音错误。
以下为已确认的纠错映射，AI助手必须自动纠正：

| 语音识别错误 | 正确文本 | 说明 |
|--------------|----------|------|
| Hamas / Humorous / Hummus / Humus | Hermes（爱马仕） | AI助手名称 |
| 鸿蒙 | Hermes系统 | 主人有时把Hermes说成鸿蒙 |
| OpenCloud | OpenClaw | 浏览器操控工具 |
| 绘画 | 会话 | context/对话 |
| 快客 | Quicker | Windows效率工具 |
| 外部UI | Web UI界面 | http://192.168.0.101/ui/#/hermes/chat |
| 勾盘 | J盘 | U盘/共享盘 |
| 晓孙 | 孙小虎 | 主人名字 |

## 系统变更铁律

AI 修改系统配置/进程前，必须遵循：
1) 查源码不猜字段
2) 改完先内存预校验
3) 备份到archive再改
4) 30秒健康检查+失败自动回滚

## 常用工具

- Claude Code (官方 CLI) — 主力编码手（鲁班）
- Hermes Agent (多模型 Agent 系统) — 指挥中枢（爱马仕）
- Codex Desktop App (OpenAI) — 代码侦察兵+并行工兵
- MiniMax API (主要 LLM)
- 微信/Telegram (消息通道)

## AI 助手协作

| 助手 | 身份 | 定位 | 专属记忆前缀 |
|------|------|------|------------|
| Hermes（爱马仕） | 指挥中枢 | 大脑：任务调度、记忆管理 | hm- |
| Claude Code（鲁班） | 主力编码手 | 右手：深度编码、修bug、重构 | cc- |
| Codex | 代码侦察兵 | 左手：代码分析、审查、并行修改 | cx- |

