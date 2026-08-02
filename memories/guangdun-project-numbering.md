---
name: guangdun-project-numbering
description: 光盾 RPA 项目编号映射表 - 主人说N号就知道是哪个项目,所有智能体共用
created: 2026-07-25
updated: 2026-07-25
tags: [光盾, 编号, 项目映射, rpa]
decayType: derived
---

# 光盾 RPA 项目编号映射表

## 规则
主人说"N号脚本"或"N号项目"时,查此表确定是哪个项目。

## 编号映射

| 编号 | 项目ID | 名称 | 类型 | 脚本路径 |
|------|--------|------|------|----------|
| 01 | taobao-search | 淘宝搜索采集 | taobao-search | (硬编码核心项目,无独立脚本) |
| 02 | doudian-opportunity | 抖店商机中心采集 | script | H:\光盾项目\抖店商机中心采集\脚本\抖店商机中心采集_v1.py |
| 03 | douyin-favorite-light | 抖音收藏夹采集(轻版) | script | H:\光盾项目\抖音收藏夹采集_轻版\脚本\抖音收藏夹采集_轻版.py |
| 04 | douyin-favorite-heavy | 抖音收藏夹采集(重版) | script | H:\光盾项目\抖音收藏夹采集_重版\脚本\抖音收藏夹采集_重版.py |
| 05 | log-verify-test | [日志验证]早夭测试 | script | H:\光盾项目\_日志系统验证测试\脚本\log_verify.py |

## 说明
- 01号(淘宝搜索采集)是核心项目,硬编码在 app.py 的 PROJECT_TYPES 里,不写 projects.json
- 02-05号是持久化项目,存在 projects.json 里
- 新建项目自动编号(已有最大编号+1)
- 编号存在 projects.json 的 icon 字段和 app.py 硬编码里
- 前端总控台图标方块显示编号数字,不显示汉字图标
