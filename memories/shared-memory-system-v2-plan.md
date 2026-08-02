---
name: shared-memory-system-v2-plan
description: 六智能体共治记忆系统 v2 完整规划——三层下放过滤 + DeepSeek 攻防加固
created: 2026-06-27
updated: 2026-06-27
status: active
source: trae
tags: [memory, plan, architecture, deepseek-reviewed, v2]
decayType: invariant
---

# 六智能体共治记忆系统 v2 规划

> 作者: TRaE(泰拉/TR) | 审查: DeepSeek V4 Pro(reasoning_effort=high)
> 攻防轮次: v1→v2(1 轮,4🔴+6🟡,整合修复后定稿)
> DeepSeek 审查文件: `I:\tmp_ds_review_v1.md`

---

## 一、主人意图(原话提炼)

> "随着日常的工作,工作记录、工作经验都是必要的资产沉积,它可以沉积到 L1,然后 L1 首先就提取出一些铁律到 L0,然后逐层的记忆下放。就是反正是把越来越泛的记忆往下沉,经常要用到的记忆留在 L1。相当于就是有三层往下过滤。过滤到最后,L3 就是一些很泛的低质量的记忆,到时候如果去找也能找得到,但是平常不用。L2 就是主要的一些替换的记忆来源。L1 就是那种比较重要的记忆。我是想要套这样的系统,这样子可以让 AI 越用越聪明。"

**核心三句话**:
1. 三层往下过滤(越泛越往下沉)
2. L1 提取铁律到 L0(上浮)
3. AI 越用越聪明(经验沉积)

---

## 二、DeepSeek 攻防结论(v1→v2)

### v1 审查发现

| 严重性 | 数量 | 关键问题 |
|--------|------|---------|
| 🔴高 | 4 | 并发写入竞态、Memos 静默故障、L0 容量溢出、无回滚方案 |
| 🟡中 | 6 | 季节性误下放、自动提炼质量、GC 误删、DB 增长、规则同步、依赖链 |
| 🟢低 | 2 | 老化曲线应指数衰减、ROI 前提 |

**最终判断**: 🟡 **有条件通过**——设计思路优秀,但在并发安全、故障监控、数据保护三个维度需加固。

### v2 整合的修复(本规划已纳入)

1. ✅ INDEX.md 全局锁(`fcntl.flock`/`msvcrt.locking`)保护读改写事务
2. ✅ Memos 心跳监控 + 看门狗 + 故障注入 system prompt 告警
3. ✅ `validate_l0_size()` 强制 2200 字符上限,超限禁自动 demote,需主人确认
4. ✅ 每 Step 前自动快照 + `rollback.py` 幂等设计
5. ✅ 季节性保护(高频经验 6 个月观察期 + 手动"永久保留"标记)
6. ✅ L2→L1 自动提炼走"待审核区",不直接进 L1
7. ✅ L3 GC 用垃圾模板黑名单 + dry-run + trash/30 天保留
8. ✅ Memos DB 90 天归档 + VACUUM
9. ✅ 共享铁律文件 `shared_rules.md`(单一真相源)
10. ✅ 优雅降级(校验失败写草稿区,不阻塞流程)

---

## 三、最终架构图(v2)

```
                ┌────────────────────────────────────────────┐
                │  L0 - 铁律与身份(永远在 system prompt)       │
                │  载体: SOUL.md / AGENTS.md / MEMORY.md /   │
                │        USER.md + shared_rules.md(单一真相) │
                │  限制: MEMORY ≤2200字符 USER ≤1375字符     │
                │  写入: 人工 + L1_PROMOTE(强制 validate_l0_  │
                │        size,超限需主人确认)                 │
                │  监控: L0_OVERFLOW_ALERT                    │
                └────────┬─────────────────────▲─────────────┘
                         │ L1_PROMOTE           │ L0_DEMOTE
                         │ (待审核区→主人确认)   │ (超容选最低命中)
                         ▼                      │
                ┌────────────────────────────────────────────┐
                │  L1 - 重要经验胶囊(开机自动注入索引)          │
                │  载体: memories/*.md (40+条已有)            │
                │  限制: ≤800字节/条,INDEX ≤50行              │
                │  写入: 6 AI 会话结束强制提炼                 │
                │        + L2_PROMOTE 自动提炼进"待审核区"     │
                │  老化: 指数衰减(非30天粗暴规则)              │
                │        - 低热度(hit<3): 30 天下放          │
                │        - 中热度(hit≥5): 90 天下放          │
                │        - 高热度(hit≥10): 180 天下放         │
                │        - seasonal 标记: 旺季前自动上浮       │
                │        - pinned 标记: 永不下放(主人设)      │
                │  锁: INDEX.md 全局锁(file_lock)            │
                └────────┬─────────────────────▲─────────────┘
                         │ L1_DEMOTE            │ L2_PROMOTE
                         │ (老化下放)            │ (待审核区)
                         ▼                      │
                ┌────────────────────────────────────────────┐
                │  L2 - 详情与替换来源(按需检索)                │
                │  载体: Memos DB traces(5733条,90天热数据) │
                │        + phoenix/facts.json(762KB)         │
                │  检索: FTS5 + 向量搜索(vec_summary)        │
                │  老化: 90天未检索 → 归档表 traces_archive   │
                │  监控: MEMOS_HEARTBEAT(每小时)              │
                │        + 看门狗进程(5分钟)                  │
                │        + 会话结束自检                       │
                └────────┬─────────────────────▲─────────────┘
                         │ L2_DEMOTE            │ L3_PROMOTE
                         │ (归档)               │ (冷检索上浮)
                         ▼                      │
                ┌────────────────────────────────────────────┐
                │  L3 - 归纳策略与归档(冷存储)                  │
                │  载体: Memos DB policies(196条,需 GC)      │
                │        + traces_archive(90天前归档)         │
                │        + L1 老化下放的胶囊归档               │
                │  检索: 仅 L0/L1/L2 都找不到时才扫(降级检索) │
                │  GC: 黑名单模板 + dry-run + trash/30天保留  │
                │  VACUUM: 每月一次,回收空间                  │
                └────────────────────────────────────────────┘
```

---

## 四、各层接口协议(统一 API)

> 统一封装为 `I:\.hermes\scripts\memory\memory.py`,6 个 AI 通过 `from memory import ...` 或 CLI 调用。

### 4.1 写入接口

```python
memory.write(level: str, content: str, metadata: dict) -> str
```

| level | 行为 | 关键约束 |
|-------|------|---------|
| L0 | 写 shared_rules.md 或 MEMORY.md | **强制 `validate_l0_size()`**,超限 raise L0OverflowError |
| L1 | 写胶囊文件 + 更新 INDEX.md | **强制 `validate_capsule.py`**,INDEX 全局锁 |
| L2 | Memos 自动捕获(无需 AI 调) | 自动 |
| L3 | Hermes daemon 自动归纳 | 自动 |

**优雅降级**:校验失败时写入 `memories/drafts/`,不阻塞流程,告警通知。

### 4.2 检索接口

```python
memory.search(query: str, levels: list = ["L0","L1","L2"], top_k: int = 5) -> list
```

| level | 检索方式 |
|-------|---------|
| L0 | 自动注入(无需主动调) |
| L1 | 扫 INDEX.md 关键词 → 加载胶囊 → 更新 hit_count/last_hit |
| L2 | FTS5 全文 + 向量搜索(vec_summary) |
| L3 | grep + FTS(降级检索,仅 L0/L1/L2 都找不到时) |

### 4.3 命中标记

```python
memory.hit(level: str, capsule_id: str) -> None
```
- L1 胶囊每次被读取,自动更新 `hit_count` 和 `last_hit`
- 实现:Hermes plugin hook(`post_tool_call` 或 `pre_llm_call`)
- 老化判断依据

### 4.4 上浮(下→上)

```python
memory.promote(from_level: str, to_level: str, id: str) -> str
```

| 路径 | 触发 | 流程 |
|------|------|------|
| L2→L1 | Hermes daemon 每周扫 FTS 高频 traces | LLM 提炼 → **写入 `memories/drafts/`** → INDEX 标 ⚠️ → 主人确认后转正 |
| L1→L0 | 主人手动 / 高频命中(hit≥20) | `validate_l0_size()` → 超限 raise → 主人选 demote 哪条 |

### 4.5 下放(上→下)

```python
memory.demote(from_level: str, to_level: str, id: str) -> None
```

| 路径 | 触发 | 流程 |
|------|------|------|
| L1→L2 | 每日扫,命中指数衰减规则 | 移到 `memories/archive/` → INDEX 删行 → metadata 留记录 |
| L2→L3 | 每周扫,90 天未检索 | INSERT INTO traces_archive + DELETE + FTS rebuild |

**季节性保护**:
- `seasonal: true` 标签的经验,旺季前 30 天自动上浮回 L1
- `pinned: true` 标签的经验,永不下放(主人设置)

### 4.6 垃圾回收

```python
memory.gc(level: str = "L3", dry_run: bool = True) -> list
```

**L3 GC 规则**(黑名单 + 双条件):
```python
GARBAGE_TRIGGERS = [
    "当处理类似需求时",
    "根据项目要求",
    "按照之前的经验",
    "当遇到类似情况",
]

def should_gc(policy):
    if any(t in policy.trigger for t in GARBAGE_TRIGGERS):
        return True
    if len(policy.content) < 30 and not has_actionable_info(policy.content):
        return True
    if policy.last_accessed is None and policy.age > 180:
        return True
    return False
```

**安全机制**:
- 默认 `dry_run=True`,先预览
- 删除时移到 `memories/trash/`,保留 30 天
- 记录 GC 日志到 `logs/gc.log`

### 4.7 健康检查

```python
memory.health_check() -> dict
```

返回:
```python
{
    "memos": {"status": "healthy|degraded|down", "last_trace_ts": "..."},
    "lock": {"status": "healthy", "contention_count": 0},
    "validator": {"status": "healthy"},
    "l0_usage": {"memory_md": "1842/2200", "user_md": "987/1375"},
    "l1_count": 42,
    "l2_count": 5733,
    "l3_count": 196,
    "overall": "healthy|degraded|down"
}
```

- Hermes daemon 每小时跑一次
- `overall=degraded` 时,下次 AI 启动注入警告到 system prompt
- `memos.down` 持续 1 小时 → 自动尝试重启 Memos 服务

---

## 五、核心数据流

```
[日常对话发生]
    ↓ Memos 自动捕获
[L2 traces 累积]
    ↓ Hermes daemon 每周归纳 + 6 AI 会话结束强制提炼
[L1 胶囊库增长] ← 经验沉积
    ↓ 高频命中(hit≥20) + 主人确认
[L0 铁律上浮] ← 系统级智慧

[反向老化]
[L1 胶囊指数衰减] → L2 archive
[L2 traces 90天未检索] → L3 traces_archive
[L3 policies 黑名单/空洞] → trash/ → 30天后删

[监控告警]
[Memos 心跳 1h] → degraded → system prompt 注入警告
[Memos 看门狗 5min] → 自动重启
[L0 容量检查] → 超限 raise → 主人确认
[GC dry-run] → 预览 → 主人确认 → 执行
```

---

## 六、5 步迁移路径(v2)

### Step 0: 加固基础设施(最急,DeepSeek 立即修复项)

**目标**: 在不动现有 40+ 胶囊的前提下,先建好安全网。

| 任务 | 输出 |
|------|------|
| 0.1 实现 `snapshot.py` | `I:\.hermes\snapshots\<timestamp>\` 完整备份 |
| 0.2 实现 `rollback.py` | 幂等回滚脚本 |
| 0.3 实现 `file_lock.py` | 跨进程文件锁(Linux fcntl / Windows msvcrt) |
| 0.4 修复 Memos 自动捕获 | 查 `I:\.hermes\memos-plugin\` 配置 + 重启服务 |
| 0.5 实现 `memos_health_check.py` | 心跳 + 看门狗 + 告警 |
| 0.6 实现 `validate_l0_size()` | L0 容量强制检查 |

**验收**: 跑测试脚本,模拟 6 AI 并发写 INDEX.md,无丢行;Memos 服务挂掉 5 分钟内自动重启。

### Step 1: 清理存量(基础修复)

| 任务 | 输出 |
|------|------|
| 1.1 给 40+ 现有胶囊补 `memos:tr_<id>` 详情指针 | 从 traces 反向匹配 |
| 1.2 写 `gc_l3.py --dry-run` | 预览要删的 policies |
| 1.3 主人确认后 `gc_l3.py --execute` | 删 100+ 空洞,移 trash/ |
| 1.4 修断链的 `TRAE-NIGHT-TASK-BOOK.md` 指针 | 找原文件或删胶囊 |
| 1.5 Memos DB VACUUM | 回收空间 |

**验收**: INDEX.md 所有胶囊都能下钻到详情;L3 policies 行数减半;DB 大小减少 20%+。

### Step 2: 老化机制落地

| 任务 | 输出 |
|------|------|
| 2.1 给 L1 胶囊 frontmatter 加 `hit_count`/`last_hit`/`seasonal`/`pinned` 字段 | 批量更新 40+ 胶囊 |
| 2.2 实现 `memory.hit()` 钩子 | Hermes plugin `post_tool_call` |
| 2.3 实现 `memory.demote()` 每日定时任务 | 指数衰减规则 |
| 2.4 实现 `memory.search()` 统一检索 | 6 AI 通过 CLI 调用 |
| 2.5 实现 `memories/archive/` 归档机制 | L1 下放去向 |

**验收**: 模拟一条胶囊 30 天未命中,自动下放 archive;旺季前 seasonal 胶囊自动上浮回 L1。

### Step 3: 上浮机制落地

| 任务 | 输出 |
|------|------|
| 3.1 实现 `L2_PROMOTE` daemon | 每周扫 FTS 高频 traces |
| 3.2 实现 `memories/drafts/` 待审核区 | 自动提炼的胶囊先入此 |
| 3.3 实现 `L1_PROMOTE` 工具 | 主人确认后 L1→L0 |
| 3.4 主人审核界面 | 简单 CLI 或 HTML 表单 |
| 3.5 共享铁律文件 `shared_rules.md` | 6 AI 配置改为引用 |

**验收**: 自动提炼 10 条候选胶囊,主人审核 3 条转正;L0 容量始终 ≤2200 字符。

### Step 4: 统一 API 封装 + 监控

| 任务 | 输出 |
|------|------|
| 4.1 封装 `memory.py` 模块 | write/search/hit/promote/demote/gc/health_check |
| 4.2 CLI 包装(`memory-cli.exe`) | 非 Python AI 也能调 |
| 4.3 Hermes daemon 集成 | 每小时 health_check + 每日 demote + 每周 promote |
| 4.4 监控面板 | Web UI 展示各层状态 |
| 4.5 6 AI 配置同步 | SOUL.md/AGENTS.md/CLAUDE.md 全部引用 shared_rules.md |

**验收**: 6 AI 任一会话结束都能正确提炼/检索/老化;监控面板显示 overall=healthy。

---

## 七、6 智能体同步机制

### 7.1 单一真相源

```
I:\.hermes\memories\shared_rules.md  ← 共享铁律(所有 AI 必读)
```

各 AI 的配置文件(SOUL.md/AGENTS.md/CLAUDE.md 等)只保留:
1. 引用 `shared_rules.md`(一行 include 指令)
2. 自己特有的能力描述
3. 个性设定

### 7.2 同步检查

`check_rule_sync.py` 每日跑一次,检查 6 个 AI 配置是否都引用了 shared_rules.md,未引用则告警。

### 7.3 写入规则

- 任何 AI 写 L1 必须用 `memory.write(L1, ...)`,内部用 `atomic_write` + `file_lock`
- 任何 AI 写 L1 前必须跑 `validate_capsule.py`(已存在)
- 任何 AI 写 L0 必须用 `memory.write(L0, ...)`,内部强制 `validate_l0_size()`

---

## 八、监控点清单

| 监控项 | 频率 | 告警条件 | 处置 |
|--------|------|---------|------|
| Memos 心跳 | 1h | last_trace > 1h 前 | system prompt 注入警告 |
| Memos 看门狗 | 5min | 进程不存在 | 自动重启 |
| L0 容量 | 每次写入 | >2200 字符 | raise,主人确认 |
| L1 INDEX 锁竞争 | 实时 | 等待 >5s | 告警,排查死锁 |
| L2 DB 大小 | 每周 | >200MB | 触发归档 |
| L3 GC | 每月 | trash/ >50 条 | 提示主人清空 |
| 健康检查汇总 | 1h | overall=degraded | system prompt 注入 |
| 6 AI 规则同步 | 每日 | 任一未引用 shared_rules | 告警 |

---

## 九、风险清单 + 已知限制

### 9.1 已知风险(🟢 低,接受)

1. **L2→L1 自动提炼质量**: 即使有审核区,主人审核积极性决定质量。建议主人每周花 10 分钟。
2. **指数衰减阈值是经验值**: hit≥10/180天 这种阈值需要跑 3-6 个月后调优。
3. **Memos DB 115MB 增长**: 90 天归档后稳定,但归档表本身也会增长,需要年度清理。

### 9.2 已知限制

1. **不能改 Hermes 源码**: 所有改动通过 plugin/hook/script 实现,主人要"外挂型"。
2. **MEMORY.md 2200 字符硬上限**: Hermes 原生限制,不可突破。
3. **6 AI 异步并发**: 必须用文件锁,不能用内存锁。
4. **Windows 路径**: 详情指针优先用 `memos:tr_<id>`,次用相对路径,禁用绝对路径。

### 9.3 回滚方案

每个 Step 执行前自动创建快照:
```
I:\.hermes\snapshots\2026-06-29_step0_before\
    ├── memories\          # 完整备份
    ├── INDEX.md
    ├── MEMORY.md
    ├── SOUL.md
    ├── AGENTS.md
    └── memos.db           # 115MB
```

回滚命令:
```bash
python I:\.hermes\scripts\memory\rollback.py --step 0 --snapshot 2026-06-29_step0_before
```

---

## 十、ROI 评估

### 投入
- Step 0: ~1.5h(基础设施加固)
- Step 1: ~1h(清理存量)
- Step 2: ~2h(老化机制)
- Step 3: ~1.5h(上浮机制)
- Step 4: ~1h(统一封装)
- **合计: ~7h 一次性搭建**

### 持续维护
- 主人每周 10 分钟审核候选经验
- Hermes daemon 自动跑其他所有

### 收益
- **AI 越用越聪明**: 经验沉积,不重蹈覆辙
- **6 AI 共享智慧**: 一个 AI 学到的,6 个都知道
- **可审计**: 所有记忆可追溯到原始对话
- **可回滚**: 出问题不会无可挽回

### DeepSeek 评估结论
> "4-6 小时搭建 + 持续维护,如果解决上述 10 个问题,ROI 是正的。前提:Memos 修复后稳定运行、自动提炼有人工审核环节、主人愿意每周花 10 分钟审核候选经验。"

---

## 十一、决策点(待主人确认)

1. **是否启动 Step 0**: 先加固基础设施(snapshot/rollback/file_lock/memos 修复/health_check)
2. **shared_rules.md 单一真相源**: 是否把现有 6 个 AI 配置文件中的铁律抽出合并
3. **季节性标签**: 哪些经验是季节性的(双 11/年货节/旺季),需要主人标记
4. **pinned 永久保留**: 哪些经验永不下放(如核心铁律)
5. **审核频率**: 主人每周审核一次,还是每两周

---

## 附录 A: DeepSeek 审查记录

- 审查文件: `I:\tmp_ds_review_v1.md`
- 审查 prompt: `I:\tmp_ds_prompt_v1.txt`
- 模型: xopdeepseekv4pro(reasoning_effort=high)
- 审查时间: 2026-06-27
- 4🔴 + 6🟡 + 2🟢,最终"有条件通过",v2 已整合全部修复

## 附录 B: 业界参考

- **Hermes 官方 4 层架构**: hermes-agent.ai/features/persistent-memory
- **MemGPT/Letta 三层**: Core/Recall/Archival Memory(UC Berkeley,22k stars)
- **mem0/Zep/Cognee 对比**: forum.letta.com/t/agent-memory-letta-vs-mem0-vs-zep-vs-cognee/88

## 附录 C: 现有资产清单(迁移基础)

- L1 胶囊: 40+ 条,覆盖 Codex/CC/Hermes/SSH/抖店/任务线
- L2 traces: 5733 条(6-13 后停,Step 0 修复)
- L2.5 facts.json: 762KB,正常
- L3 policies: 196 条(大量空洞,Step 1 GC)
- 索引 INDEX.md: 已分类,50 行硬上限
- 校验脚本: `validate_capsule.py`(已有)
- 原子写: `mem_lock.py`(已有,需补 file_lock)
- 提炼骨架: `distill_capsule.py`(已有)

---

**文档状态**: v2 定稿,待主人确认启动 Step 0。

---

## v2 执行日志（2026-07-22 Codex Desktop 启动）

**状态**: planning → **active** (Step 0-4 基础设施全部落地)

### A 系列（Codex Desktop 完成）

| 任务 | 状态 | 产出 |
|------|------|------|
| A1 快照 | ✅ | `/home/simon/.hermes/snapshots/20260722_195814_pre-v2-archive-build` (218文件, 105.6MB) |
| A2 建目录 | ✅ | `trash/` `pending/` 已创建 |
| A3 shared_rules.md | ✅ | 单一真相源，2487字符（限制3000） |
| A4 check_rule_sync.py | ✅ | 8AI同步检查脚本 |
| A5 memos_watchdog.py | ✅ | Memos看门狗 |
| A6 health_check.py | ✅ | 统一健康检查，已跑首次=degraded（预期） |
| A7 l3_gc.py | ✅ | L3垃圾回收 |
| A8 l1_demote.py | ✅ | L1→L2老化下放 |
| A9 l1_promote.py | ✅ | L1→L0上浮（含validate_l0_size） |
| A10 l2_promote.py | ✅ | L2→L1自动提炼进待审核区 |
| A11 memory.py | ✅ | 统一memory.write()封装 |
| A12 archive-session skill | ✅ | SKILL.md 已写 |
| A13 衰减扫描 | ✅ | 20个胶囊标记归档候选 |
| A14 定时任务 | ✅ | decay_scan_cron.sh + crontab + systemd timer |
| A15 文档更新 | ✅ | 本段 |

### B 系列（交 Claude Code 执行）

| 任务 | 状态 | 说明 |
|------|------|------|
| B1 升级CC stop钩子 | ✅CC完成 | 加archive_if_worthy,改文件→归档shared-session-archive |
| B2 同步Win侧CC钩子 | ✅CC完成 | 改hermes-memory-remind.py(实际生效的hook) |
| B3 写归档铁律注入段 | ✅CC完成 | shared-archive-iron-rule.md(操作手册) |
| B4 注入到8agent | ✅CC完成 | codex/CC/trae/hermes/OpenClaw,去重各留1段 |
| B5 部署skill | ✅CC完成 | 3agent均已存在内容一致 |
| B6 定时脚本验证 | ✅CC完成 | 修--output→--report bug,cron能生成报告 |
| B7 端到端验证 | ✅CC完成 | health_check=healthy,修4个A系列bug |

### 新增基础设施

| 组件 | 路径 | 说明 |
|------|------|------|
| paths.py | `scripts/memory/paths.py` | 跨平台路径自适应（Win/WSL） |
| shared_rules.md | `memories/shared_rules.md` | 单一真相源 |
| memos_watchdog.py | `scripts/memory/memos_watchdog.py` | Memos看门狗 |
| health_check.py | `scripts/memory/health_check.py` | 统一健康检查 |
| l3_gc.py | `scripts/memory/l3_gc.py` | L3垃圾回收 |
| l1_demote.py | `scripts/memory/l1_demote.py` | L1→L2下放 |
| l1_promote.py | `scripts/memory/l1_promote.py` | L1→L0上浮 |
| l2_promote.py | `scripts/memory/l2_promote.py` | L2→L1提炼 |
| memory.py | `scripts/memory/memory.py` | 统一封装 |
| check_rule_sync.py | `scripts/memory/check_rule_sync.py` | 8AI同步检查 |
| archive-session | `skills/archive-session/SKILL.md` | 归档技能 |
| decay_scan_cron.sh | `scripts/memory/decay_scan_cron.sh` | 定时扫描 |
