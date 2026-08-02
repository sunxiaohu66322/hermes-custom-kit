---
name: openclaw-dream-deep-dive
description: 深挖 OpenClaw memory-lancedb-pro 梦境反思功能源码，对比 Hermes 记忆系统，给落地方案
created: 2026-06-28
tags: [memory, reflection, openclaw, hermes, 对比, 调研]
---

# OpenClaw 梦境反思深挖报告

## 1. 执行摘要

OpenClaw 的"梦境"(`memoryReflection`)是在会话结束(`/new`/`/reset`)时自动触发的一次"反思总结":读最近 120 条对话 → 喂给一个独立 AI agent → 让它按 10 个固定章节(Context/Decisions/User-model/Agent-model/Lessons/Invariants/Derived 等)输出结构化 markdown → 落盘到 LanceDB + markdown 文件。核心亮点有三:**①用 logistic 衰减公式区分 6 种记忆类型的"保质期"(长期规则 45 天半衰,短期教训 7 天半衰);②用 MMR 多样性算法做 shortlist 36→final 13 的去重;③用 `after_tool_call` 钩子自动捕获工具错误签名,下次反思时提醒 AI 写进教训**。Hermes 现在是纯文本胶囊+无衰减+无错误闭环,这五条机制里有 3 条值得直接抄、1 条要改、1 条不适合。

---

## 2. 五个核心机制实现细节

### 2.1 触发机制

**源码位置**: `index.ts:2479-2511`

**怎么触发**: 注册了 3 个钩子织成"兜底网":
- `command:new` + `command:reset`(主路径,`registerDurableCommandHook`,priority 12)
- `before_reset`(兜底,`api.on`,priority 12)—— 当 command 钩子没拦到时,这个会兜

**关键代码** (`index.ts:2479-2480`):
```typescript
registerDurableCommandHook("command:new", runMemoryReflection, ..., "memory-reflection");
registerDurableCommandHook("command:reset", runMemoryReflection, ..., "memory-reflection");
```

**防重复触发**: 12 秒去重窗口(`REFLECTION_TRIGGER_DEDUPE_MS = 12_000`,`index.ts:2014`),用 `Map<triggerKey, timestamp>` 记录,同一个 action+sessionKey+sessionFile 组合 12 秒内只跑一次。

**同步还是异步**: **同步阻塞**。`runMemoryReflection` 是 async,被 `registerDurableCommandHook` 包装后 `await`,会卡住 `/new` 命令直到反思跑完。默认超时 20 秒(`DEFAULT_REFLECTION_TIMEOUT_MS = 20_000`)。

**三层 fallback 链** (`index.ts:1001-1125`):
1. embedded runner(`runEmbeddedPiAgent`,首选,进程内调用)
2. CLI fallback(`spawn openclaw agent --local`,子进程)
3. 静态文本兜底(`buildReflectionFallbackText`,写一句"反思失败,只存指针")

**大白话**: 主人打 `/new`,系统先暂停 20 秒内做完"翻聊天记录→AI 总结→存档"再开新会话。AI 挂了就降级用命令行再调一次,再挂就写一句"这次没总结成功"。

---

### 2.2 衰减算法(logistic decay)

**源码位置**: `src/reflection-ranking.ts:12-25`

**核心公式**:
```typescript
export function computeReflectionLogistic(ageDays, midpointDays, k): number {
  return 1 / (1 + Math.exp(safeK * (safeAgeDays - safeMidpointDays)));
}
```
这就是主人问的 `weight = 1 / (1 + exp(k * (ageDays - midpointDays)))`。

**最终分数** = `logistic × baseWeight × quality × fallbackFactor`(fallback 生成的记忆乘 0.x 惩罚)

**6 种记忆类型的参数**(`reflection-item-store.ts:46-54` + `reflection-mapped-metadata.ts:38-41`):

| 类型 | midpointDays | k | baseWeight | quality | 人话含义 |
|------|-------------|-------|-----------|---------|---------|
| invariant(不变规则) | 45 | 0.22 | 1.1 | 1.0 | 长期铁律,45 天半衰,慢慢过期 |
| derived(派生经验) | 7 | 0.65 | 1.0 | 0.95 | 短期手感,7 天半衰,快速淘汰 |
| decision(决策) | 45 | 0.25 | 1.1 | 1.0 | 长期决定,和 invariant 类似 |
| user-model(用户画像) | 21 | 0.30 | 1.0 | 0.95 | 中期偏好,3 周半衰 |
| agent-model(AI 画像) | 10 | 0.35 | 0.95 | 0.93 | 短期行为模式,10 天半衰 |
| lesson(教训) | 7 | 0.45 | 0.9 | 0.9 | 短期教训,7 天半衰,权重最低 |

**为什么这么设**: 越稳定不变的东西 midpoint 越大(45 天)、k 越小(0.22,平缓过渡);越易变的东西 midpoint 越小(7 天)、k 越大(0.65,快速淘汰)。**参数存在 metadata 里**(`decayMidpointDays`/`decayK`/`baseWeight`/`quality`),每条记忆自带,不是全局配置。

**retriever 还有一套独立衰减**(`retriever.ts:794`): `0.5 + 0.5 × exp(-ageDays/halfLife)`,halfLife=60 天,底分 0.5(永不归零),访问次数多会延长 halfLife(强化因子 0.5,上限 3 倍)。

**大白话**: 像水果保质期标签——"长期铁律"贴 45 天保质期、慢慢坏;"短期手感"贴 7 天保质期、一周就烂。坏到一半(weight=0.5)就当"半衰"。AI 画像比用户画像坏得快,因为 AI 行为易变。

---

### 2.3 去重机制(shortlist 36 → final 13)

**源码位置**: `src/reflection-selection.ts:3-4, 21-75`

**数值常量**:
```typescript
export const DERIVED_FOCUS_V2_SHORTLIST_TARGET = 36;
export const DERIVED_FOCUS_V2_FINAL_TARGET = 13;
```

**三层去重**:

**第一层·存入时向量去重**(`index.ts:2401`): `vectorSearch` 阈值 0.95,相似度 >0.95 直接 `continue` 不存。

**第二层·softKey 硬去重**(`reflection-selection.ts:63`): 同一个 `softKey`(归一化后的关键词)已经选过 → 乘 0.08(几乎淘汰)。

**第三层·Jaccard 相似度分层惩罚**(`reflection-selection.ts:72-74`):
```typescript
if (maxOverlap >= 0.85) multiplier *= 0.12;
else if (maxOverlap >= 0.70) multiplier *= 0.35;
else if (maxOverlap >= 0.55) multiplier *= 0.7;
```

**MMR 多样性排序**(`buildDiversityAwareReflectionOrder`,`reflection-selection.ts:21-42`): 贪心循环——每轮从剩余候选里选 `adjustedDiversityScore` 最高的(=原始分 × 多样性惩罚因子),选完移除,直到凑够 13 条。

**大白话**: 先按分数选 36 条候选,再用"关键词重叠度"打分,几乎重复的狠扣(乘 0.08-0.12),有点像的轻扣(乘 0.7),最后挑 13 条最不重样的。像选菜——先按好吃选 36 道,再保证不重样挑 13 道上桌。

---

### 2.4 Markdown 镜像双写

**源码位置**: `index.ts:1367-1408`(auto-capture 镜像) + `index.ts:2338-2361`(反思文件落盘)

**写入路径规则**:
- auto-capture 镜像: `${agentWorkspace}/memory/${YYYY-MM-DD}.md`(按 agent workspace 区分,没有就 fallback 到 `memory-md/`)
- 反思文件: `${workspace}/memory/reflections/${YYYY-MM-DD}/${HHMMSSmmm}-${agentToken}-${sessionToken}.md`

**文件名格式**: 反思文件用 `时间戳-agent-session.md`,冲突时加随机后缀(`index.ts:2344-2357`,最多重试 10 次)。

**双写时机**: **同步**。auto-capture 在 `store.store()` 之后立刻 `await mdMirror()`;反思文件用 `writeFile(flag: "wx")` 排他写。

**失败处理**: **只 warn 不回滚**(`index.ts:1404-1406`):
```typescript
} catch (err) {
  api.logger.warn(`mdMirror: write failed: ${String(err)}`);
}
```
LanceDB 写成功但 md 失败 → 不回滚 LanceDB,md 这条就丢了。反向亦然(反思文件写失败直接 throw,但 LanceDB 已经写了)。

**大白话**: 数据库是主存储,markdown 是给人看的副本。数据库写成功后顺手追加一行到当天的 md 文件,追加失败就算了(不删数据库)。反思报告单独存一个带时间戳的 md 文件,文件名冲突就加随机串重试。

---

### 2.5 错误闭环

**源码位置**: `index.ts:2055-2089`(捕获) + `index.ts:741-751`(签名) + `index.ts:2150-2167`(注入提醒)

**错误签名怎么生成** (`normalizeErrorSignature`,`index.ts:741`):
```typescript
return redactSecrets(text).toLowerCase()
  .replace(/[a-z]:\\[^ \n]+/gi, "<path>")    // Windows 路径归一
  .replace(/\/[^ \n]+/g, "<path>")            // Unix 路径归一
  .replace(/\b0x[0-9a-f]+\b/gi, "<hex>")     // 内存地址归一
  .replace(/\b\d+\b/g, "<n>")                 // 数字归一
  .replace(/\s+/g, " ").trim().slice(0, 240);
```
然后 `sha256Hex(signature).slice(0, 16)` 取前 16 字符做 hash。

**捕获时机**: `after_tool_call` 钩子(priority 15),两种来源:
- `event.error`(工具直接报错,`source: "tool_error"`)
- `event.result` 文本里包含错误关键词(`containsErrorSignal` 匹配 `error:|exception:|traceback|命令未找到|错误:` 等,`source: "tool_output"`)

**去重逻辑** (`addReflectionErrorSignal`,`index.ts:1524-1538`):
- `signatureSet.has(hash)` → 直接 return(默认开启 `dedupeErrorSignals`)
- 单会话最多 30 条,超了从头删
- 30 分钟 TTL(`DEFAULT_REFLECTION_SESSION_TTL_MS`)

**怎么提醒**:
- **实时提醒**(`before_prompt_build`,`index.ts:2150`): 注入 `<error-detected>` 块,提示"考虑写进 `.learnings/ERRORS.md`"
- **反思时提醒**(`index.ts:2258`): 把错误信号塞进反思 prompt 的"Recent tool error signals"段,让 AI 在"Lessons & pitfalls"章节自动消化

**反思成功后清空**(`index.ts:2464`): `reflectionErrorStateBySession.delete(sessionKey)`,闭环。

**大白话**: 工具一报错,系统就把错误信息"脱敏+归一化"(把路径、数字、内存地址换成占位符)算个指纹存起来。同一种错误只存一次。下次 AI 干活前先塞个纸条"上次这工具报错了,注意";会话结束反思时再塞一次"这些错你写进教训本"。反思跑完,错误清单清空。

---

## 3. 与 Hermes 记忆系统对比表

| 维度 | OpenClaw 梦境 | Hermes L0-L3 | 差距 |
|------|--------------|--------------|------|
| **触发** | 自动钩子(`/new`/`/reset`/`before_reset`),12 秒去重 | 关键词触发(主人说"收工/保存"),无防重 | OpenClaw 全自动,Hermes 靠人喊 |
| **执行时机** | 同步阻塞 20 秒,卡住新会话 | 主人主动调脚本,不卡对话 | Hermes 不阻塞,但易忘做 |
| **记忆分层** | 单层 LanceDB + md 镜像(2 份) | L0/L1/L2/L2.5/L3 五层 | Hermes 更细,但层间无衰减衔接 |
| **衰减算法** | logistic,6 类型 6 套参数,midpoint 7-45 天 | **无衰减**,永久存储 | Hermes 会膨胀,OpenClaw 会自洁 |
| **去重** | 向量 0.95 + softKey + Jaccard 三层 MMR | 靠"同类合并"铁律(纯文本约束,遵循 60-70%) | OpenClaw 算法强,Hermes 靠纪律 |
| **错误闭环** | `after_tool_call` 自动捕获+签名+去重+注入提醒 | **无**,错误靠主人/AI 自觉写胶囊 | OpenClaw 全自动,Hermes 全靠人 |
| **写入校验** | 无校验脚本,靠代码层防御 | `validate_capsule.py` 强制校验 | Hermes 更严(防格式乱) |
| **原子写** | `writeFile(flag:"wx")` + appendFile,无原子写 | `mem_lock.py` 的 `atomic_write` | Hermes 更安全(防并发丢) |
| **markdown 双写** | 有,按日期分文件,失败只 warn | **无**,只有 memories/*.md 单份 | OpenClaw 多一份人读副本 |
| **fallback 链** | embedded→CLI→静态文本,三层 | distill→validate→atomic_write,无降级 | OpenClaw 更鲁棒 |
| **重试** | `runWithReflectionTransientRetryOnce`,瞬态错误重试 1 次,1-3 秒退避 | 无重试 | OpenClaw 抗网络抖动 |
| **检索** | 向量+BM25 混合 + cross-encoder rerank | grep + Memos FTS | OpenClaw 语义强,Hermes 关键词强 |

---

## 4. 可抄到 Hermes 的 5 条经验

### 🟢 能直接抄(2 条)

**① logistic 衰减算法 + 6 类型参数表**
- **抄什么**: `computeReflectionLogistic` 公式 + 6 类型(midpoint/k)参数表
- **怎么用**: 给 Hermes L1 胶囊加 frontmatter 字段 `decayType: invariant|derived|lesson|...` + `decayMidpointDays` + `decayK`,sentinel 哨兵定期扫胶囊算 weight,weight<0.2 的标记"归档候选"
- **为什么**: Hermes 现在永久存储会膨胀,OpenClaw 这套参数已经调好,直接用现成的

**② markdown 双写(按日期分文件)**
- **抄什么**: `${workspace}/memory/${YYYY-MM-DD}.md` 追加写模式
- **怎么用**: `atomic_write` 写完胶囊后,顺手 `atomic_append` 一行到当天 md,失败只 log 不回滚
- **为什么**: Hermes 现在只有 memories/*.md 散落文件,主人想"翻某天干了啥"无入口,双写给个人看的副本

### 🟡 要改才能用(2 条)

**③ 错误闭环(捕获+签名+提醒)**
- **抄什么**: `normalizeErrorSignature`(路径/数字归一化)+ sha256 取前 16 + signatureSet 去重
- **改什么**: OpenClaw 用 `after_tool_call` 钩子,Hermes 没有钩子层。**改成**: sentinel 哨兵扫 Memos `traces` 表里的 tool_call 失败记录,归一化签名后存到 `memories/error-signatures.json`,下次会话开始时注入到 prompt
- **为什么**: Hermes 错误现在全靠主人/AI 自觉记,容易漏。但要改成无钩子架构

**④ MMR 多样性去重(shortlist→final)**
- **抄什么**: softKey 完全相同乘 0.08 + Jaccard 分层惩罚(0.85→0.12, 0.70→0.35, 0.55→0.7)
- **改什么**: OpenCl shortlist 36→final 13 是给"派生经验注入"用的,Hermes 不注入。**改成**: sentinel 整理胶囊时,用同样的 Jaccard 算法对 `memories/*.md` 做相似度扫描,>0.85 的提示主人合并
- **为什么**: Hermes 现在靠"同类合并"铁律(遵循 60-70%),算法补强到 95%+

### 🔴 不适合(1 条,见下节)

---

## 5. 不建议抄的部分

**❌ 同步阻塞触发(command:new / 20 秒卡顿)**
- OpenClaw 在 `/new` 时同步 `await` 反思,卡 20 秒。Hermes 是多 agent 共治(6 个 AI),主对话不能卡。**应该用 sentinel 哨兵空闲触发**,不阻塞主对话。

**❌ embedded runner + CLI fallback 三层链**
- OpenClaw 自己有 `runEmbeddedPiAgent` 进程内调用。Hermes 走 `distill_capsule.py` 脚本就够了,不需要三层降级——脚本失败就失败,下次 sentinel 再跑。

**❌ vectorSearch 0.95 向量去重**
- Hermes 没有向量索引(Memos 有但不让碰),纯文本 Jaccard 就够,不需要上向量。

**❌ 10 章节固定模板(Context/Decisions/User-model/...)**
- OpenClaw 给反思 AI 的 prompt 模板太重(10 个章节)。Hermes 胶囊格式已经是"触发/判断/行动/避坑/详情"5 段,更精简,不要倒退。

---

## 6. 落地建议(3 个方案给主人选)

### 方案 A:激进全抄(约 2-3 天)
- 给 L1 胶囊加 `decayType`/`midpointDays`/`k` 三个 frontmatter 字段
- sentinel 哨兵扫胶囊算 logistic weight,<0.2 标记归档
- 加 markdown 双写(日期分文件)
- 加错误签名捕获(扫 Memos traces)
- 加 Jaccard 相似度扫描提示合并
- **好处**: 一步到位,OpenClaw 五大机制全有
- **风险**: 改动大,要先给所有现有胶囊补 decayType 字段(批量脚本)

### 方案 B:温和挑选(约 1 天)✅ 推荐
- **只抄 2 条🟢**: logistic 衰减 + markdown 双写
- 给新胶囊默认 `decayType: derived`(midpoint=7,k=0.65),重要手工标 `invariant`(midpoint=45,k=0.22)
- sentinel 每天扫一次,weight<0.2 的移到 `memories/archive/`
- `atomic_write` 胶囊后,顺手 `atomic_append` 到 `memories/daily/${YYYY-MM-DD}.md`
- **好处**: 改动小,先解决"膨胀"和"无日期入口"两个最痛的点
- **风险**: 错误闭环和去重留到下期

### 方案 C:最小改动(约 2 小时)
- **只抄 1 条🟢**: markdown 双写
- 在 `mem_lock.py` 加一个 `atomic_append_daily_summary(text)` 函数
- `distill_capsule.py` 写完胶囊后自动调一次
- **好处**: 立刻有"按天翻记录"的入口,零风险
- **风险**: 衰减和去重都没解决,胶囊还会继续膨胀

---

## 附:关键源码文件清单

| 机制 | 文件 | 关键行号 |
|------|------|---------|
| 触发钩子 | `index.ts` | 2479-2511 |
| 三层 fallback | `index.ts` | 1001-1125 |
| logistic 公式 | `reflection-ranking.ts` | 12-25 |
| 6 类型参数 | `reflection-item-store.ts` + `reflection-mapped-metadata.ts` | 46-54 / 38-41 |
| shortlist 36→13 | `reflection-selection.ts` | 3-4, 21-75 |
| mdMirror | `index.ts` | 1367-1408 |
| 错误签名 | `index.ts` | 741-751, 2055-2089 |
| 重试机制 | `reflection-retry.ts` | 32-84, 144-180 |
