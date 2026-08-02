# 记忆系统优化方案 v1 — 四维度+标签路由+闲置去重

> 起草:2026-06-28
> 状态:待 DeepSeek 审查
> 灵感来源:某博主方案 + 现有六智能体共治记忆系统

---

## 一、背景:现有记忆系统现状

### 1.1 四层架构(已落地)

| 层 | 载体 | 内容 | 状态 |
|----|------|------|------|
| L0 指令层 | MEMORY.md / USER.md / AGENTS.md | 铁律+身份+索引 | ✅ 运行中 |
| L1 速查层 | memories/*.md(40+ 胶囊) | 精炼经验,trigger/procedure/verification/boundary | ✅ 运行中 |
| L2 详情层 | memos.db traces 表(5733 条) | 原始对话回合 | ⚠️ 已停 8 天(Memos 没修) |
| L3 归纳层 | memos.db policies 表(140 条,刚删 56 条空洞) | 自动归纳策略 | ⚠️ 质量低 |

### 1.2 L3 policies 表结构(现状,30+ 字段)

关键字段:
- `trigger` — 触发条件(什么时候用)
- `procedure` — 执行步骤(怎么做)
- `verification` — 验证方法(怎么确认成功)
- `boundary` — 边界/避坑(什么时候不能用)

其他字段:`support`(支持数)、`gain`(收益)、`status`(candidate/active/archived)、`experience_type`(success_pattern/repair_validated/...)、`evidence_polarity`、`salience`、`confidence`、`source_episodes_json`、`source_feedback_ids_json`、`source_trace_ids_json`、`induced_by`、`decision_guidance_json`、`verifier_meta_json`、`skill_eligible`、`vec`(向量)、`created_at`、`updated_at`、`share_scope`、`share_target`、`shared_at`、`edited_at`

### 1.3 现有问题

1. **字段太多**:30+ 字段,大部分用不到,检索时噪音大
2. **无标签系统**:只能用 vec 向量检索或全文搜索,不精准
3. **去重质量低**:Hermes daemon 自动归纳的 policies 有 28.6% 是空洞(已手动删 56 条)
4. **L1↔L3 断链**:L1 胶囊的"详情->"指针没用 memos trace_id,下钻不下去
5. **检索效率低**:140 条 policies 全表扫或向量查,没有精准过滤

---

## 二、博主方案核心思想

主人发来的博主方案原文:
> 用结构化行为回溯备忘录加精准标签路由,配合传统 SQL 数据库,仅提取目标、方案、结果、痛点四个核心维度,通过标签精准检索,再利用闲置时段调用大模型去重合并

### 2.1 四个核心维度

| 维度 | 含义 | 对应现有字段 |
|------|------|-------------|
| **目标** | 这条经验解决什么问题 | trigger |
| **方案** | 具体怎么做的 | procedure |
| **结果** | 做完后怎么验证成功/收益 | verification + gain |
| **痛点** | 踩了什么坑/边界 | boundary |

### 2.2 精准标签路由

- 给每条 policy 打 1-5 个标签
- 标签类型:领域(codex/cc/hermes/ssh/douyin)、类型(bug/feature/config/deploy)、优先级(常用/偶尔/冷门)
- 检索时先用标签过滤,再查内容

### 2.3 闲置时段大模型去重合并

- 定时任务(闲置时段,如凌晨)
- 扫描相似 policies(标签重叠 + 内容相似)
- 调 LLM 合并:保留精华,丢弃冗余
- 合并前备份,合并后验证

---

## 三、融合方案设计

### 3.1 核心理念:博主方案 × 现有系统

博主方案的"四维度"跟现有 policies 表高度吻合(目标=trigger/方案=procedure/结果=verification+gain/痛点=boundary),**不是推倒重来,而是精简+增强**:

1. **精简**:30+ 字段 → 4 核心 + tags + 元数据(约 10 个字段)
2. **增强**:加 tags 字段,实现标签路由
3. **新增**:闲置去重任务,定时调 LLM 合并

### 3.2 新表结构设计(建议新建 policy_v2 表,不破坏现有)

```sql
CREATE TABLE policy_v2 (
  id            TEXT PRIMARY KEY,          -- 复用原 id
  -- 四个核心维度(博主方案)
  goal          TEXT NOT NULL,              -- 目标(原 trigger):解决什么问题
  plan          TEXT NOT NULL,              -- 方案(原 procedure):具体怎么做
  result        TEXT NOT NULL,              -- 结果(原 verification+gain):验证方法+收益
  pain          TEXT NOT NULL,              -- 痛点(原 boundary):踩坑/边界
  -- 标签路由(博主方案核心)
  tags          TEXT NOT NULL DEFAULT '[]',  -- JSON 数组,如 ["codex","bug","常用"]
  -- 元数据(精简到必要)
  status        TEXT NOT NULL DEFAULT 'active',  -- active/archived
  source        TEXT NOT NULL DEFAULT '',    -- 来源(trace_id 或手工)
  created_at    INTEGER NOT NULL,
  updated_at    INTEGER NOT NULL,
  hit_count     INTEGER NOT NULL DEFAULT 0,  -- 被命中次数(老化用)
  last_hit_at   INTEGER                      -- 最后命中时间
) STRICT;

-- 标签索引(精准路由核心)
CREATE INDEX idx_policy_v2_tags ON policy_v2(tags);
CREATE INDEX idx_policy_v2_status ON policy_v2(status);
```

### 3.3 标签体系设计

| 标签类别 | 示例标签 | 用途 |
|---------|---------|------|
| **领域** | codex, cc, hermes, ssh, douyin, task-pipeline, memory | 按工具/系统分类 |
| **类型** | bug, feature, config, deploy, ops, refactor | 按任务类型 |
| **频率** | 常用, 偶尔, 冷门 | 按使用频率(老化用) |
| **季节** | double11, 年货节, 旺季 | 电商季节性保护 |

### 3.4 检索流程(标签路由优先)

```
AI 遇到问题
  ↓
1. 提取关键词 + 推测标签
  ↓
2. 用标签过滤:SELECT * FROM policy_v2 WHERE tags LIKE '%codex%' AND status='active'
  ↓
3. 命中数 < 5:直接用
   命中数 > 5:加关键词二次过滤
   命中数 = 0:降级到 vec 向量检索(兜底)
  ↓
4. 命中后 hit_count + 1,更新 last_hit_at
```

### 3.5 闲置去重任务设计

**触发**:每天凌晨 3 点(或闲置时段检测)
**流程**:
1. 扫描所有 active policies
2. 按标签分组,组内计算相似度(编辑距离或向量余弦)
3. 相似度 > 0.8 的对,调 LLM 判断是否可合并
4. LLM 返回合并方案:保留 A / 保留 B / 合并成 C
5. 主人确认后执行(草稿区机制,不直接生效)
6. 合并后备份原条目到 policy_archive 表

**LLM Prompt 模板**:
```
以下是两条相似的策略,请判断是否可合并:
策略A: goal={A.goal}, plan={A.plan}, result={A.result}, pain={A.pain}
策略B: goal={B.goal}, plan={B.plan}, result={B.result}, pain={B.pain}

判断:
1. 是否重复(目标+方案高度重合)?
2. 如可合并,输出合并后的四维度
3. 如不可合并,说明原因
```

---

## 四、实施步骤

### Step A:建新表 + 迁移(不影响现有)
1. 在 memos.db 新建 policy_v2 表
2. 写迁移脚本:把现有 140 条 policies 的 trigger/procedure/verification/boundary 映射到 goal/plan/result/pain
3. 自动打标签:基于关键词规则(codex/cc/hermes 等)+ LLM 辅助打标签
4. 验证:对比迁移前后数据完整性

### Step B:检索层切换
1. 修改 Hermes MemTensorProvider,优先查 policy_v2
2. policy_v2 查不到时,降级查旧 policies(过渡期兼容)
3. 加标签路由逻辑

### Step C:闲置去重任务
1. 写去重脚本(相似度计算 + LLM 合并)
2. 加 cron 任务(每天凌晨)
3. 主人审核界面(草稿区 → 转正)

### Step D:清理旧表
1. 观察 30 天,确认 policy_v2 稳定
2. 把旧 policies 表重命名为 policies_deprecated
3. 不删,保留作为历史备份

---

## 五、风险点

1. **迁移风险**:140 条数据迁移可能丢字段(有快照备份,可回滚)
2. **标签质量**:自动打标签可能不准(先规则+LLM,后人工审核)
3. **LLM 去重成本**:每天调 LLM 合并,有 API 成本(闲置时段用便宜模型)
4. **双表过渡期**:policy_v2 和 policies 并存,查询逻辑变复杂(过渡期 30 天)
5. **标签膨胀**:标签太多反而难管理(限制每条 1-5 个标签,标签总数上限 50)

---

## 六、预期效果

1. **检索快**:标签过滤 O(log n),比全表扫快 10 倍
2. **去重自动**:闲置时段自动合并,不需要主人手动清理
3. **字段少**:30+ → 10 个,写入/读取都简单
4. **可扩展**:标签体系可灵活扩展(加新领域/新类型)

---

## 七、需要 DeepSeek 审查的问题

1. **新表 vs 改旧表**:新建 policy_v2 还是直接改 policies?哪种风险更低?
2. **标签存储**:tags 用 JSON 数组字符串,还是建独立的 policy_tags 关联表?
3. **去重时机**:每天凌晨全量扫,还是增量扫(只扫最近 7 天更新的)?
4. **LLM 选型**:去重用哪个模型?(Minimax 便宜 / DeepSeek Pro 准 / 本地模型免费)
5. **兼容期**:双表并存多久合适?30 天够吗?
6. **标签路由 vs 向量检索**:标签路由精准但需要人工打标签,向量检索自动但不精准,如何平衡?
