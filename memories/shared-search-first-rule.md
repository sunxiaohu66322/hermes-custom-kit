---
name: shared-search-first-rule
description: 铁律——创建任何新功能/工具/脚本前，必须先搜现成方案再动手，禁止上来就自己造轮子
created: 2026-07-02
updated: 2026-07-31
status: active
tags: [iron-law, search-first, workflow, mandatory, no-reinvent, all-agents]
decayType: invariant
---

# ⛔ 先搜再造铁律（所有AI强制遵守，违反=返工浪费）

## 触发条件
凡要创建新功能/新工具/新脚本/新模块时，**必须先执行搜索流程**，不可直接动手写代码。

## 搜索流程（不可跳过）
1. 提取核心技术关键词（中英文各一组）
2. 至少搜2个渠道交叉验证：
   - GitHub（`gh search repos` 或 `mcp__github__search_repositories`）
   - 中文社区（CSDN/掘金/知乎）
   - npm/pypi（如有库需求）
   - Everything本地（端口54322）
   - CodeGraph（如项目已索引）
   - 记忆库（`search_files pattern=关键词 path=/mnt/i/.hermes/memories`）
3. 找到2-3个相关方案，提取可复用点
4. 向主人汇报："找到X个现成方案，推荐用A因为...，也可组合B+C"
5. 获得确认后才动手写

## 判断标准
- 有成熟方案(star>100) → 直接用/封装，不重写
- 有小项目(star<10)但思路对 → 参考逻辑自己写
- 完全无现成 → 标"首次遇到"，自己写，写完生成胶囊

## 强制执行机制
1. **pre_llm_call hook**：检测到代码任务关键词（写代码/实现/开发/新建.py/.js等）时，注入提醒
2. **routing-enforcement skill**：代码任务路由前检查是否已搜索
3. **search-router skill**：自动匹配任务类型→搜索渠道
4. **research-first skill**：熔断机制——同一方向失败2次→强制重新搜索

## 避坑
- ❌ 跳过搜索直接写 → 90%概率重复造轮子，主人会打回重来
- ❌ 只搜1个渠道 → 容易漏掉更好的方案
- ❌ 搜完不汇报就动手 → 主人可能有更好的选择
- ❌ 凭印象说"没有现成方案" → 没搜过不许说没有

## 相关资源
- 搜索渠道速查：见 `search-sources-handbook.md`（本目录）
- 路由规则详情：`skills/ai/search-router/SKILL.md`
- 调研协议详情：`skills/ai/research-first/SKILL.md`
- 原始胶囊：`cc-search-before-build-iron-law.md`
