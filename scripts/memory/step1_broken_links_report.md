# Step1 断链指针扫描与修复报告

> 生成时间: 2026-06-28
> 扫描范围: `I:\.hermes\memories\*.md` 全部胶囊文件
> 修复脚本: `I:\.hermes\scripts\memory\step1_fix_broken_links.py`
> 快照备份: `I:\.hermes\snapshots\20260628_020010_step1_before`

---

## 1. 扫描概况

| 项目 | 数量 |
|------|------|
| 扫描的胶囊总数 | 47 个 `.md`(排除 INDEX.md / MEMORY.md / USER.md) |
| INDEX.md 中登记的胶囊 | 41 个 |
| 目录中实际存在但未登记的胶囊 | 6 个 |
| Grep 命中"详情-> / 详见 / 下钻"的行 | 31 行 |
| 其中真正指向文件/资源的指针 | 约 20 条 |
| 非指针(标题/规范说明/文档说明) | 约 11 条 |

### 未登记在 INDEX.md 的 6 个胶囊(附带发现,本次不处理)
1. `cc-openclaw-e-drive-deployment.md`
2. `cx-error-log.md`(INDEX 用的是 `shared-error-log.md`)
3. `hm-demotion-notice.md`
4. `shared-memory-system-v2-plan.md`
5. `tr-101-https-via-103-proxy.md`
6. `tr-test-co-governance.md`

---

## 2. 关键纠正:archive 目录确实存在

初查用 Glob 工具扫描 `I:\.hermes\memories\archive\**\*` 返回"No file found",一度误判 archive 目录不存在。后用 PowerShell `Test-Path` + `Get-ChildItem -Recurse` 复核,**archive 目录存在,内含 6 个 .md 文件**:

- `archive/cc-ecnnrefused-18765-fix-summary.md`
- `archive/cc-webui-recovery.md`
- `archive/cx-codex-config-reset-root-cause.md`
- `archive/cx-codex-launch-chain.md`
- `archive/cx-codex-sandbox-stuck-fix.md`
- `archive/cx-model-tier-xfyun-maas.md`

> 结论: 所有指向 `memories/archive/xxx.md` 的指针**均非断链**,指向的文件都真实存在。
> 教训: Glob 工具对 `I:\` 开头的 Windows 绝对路径 + 反斜杠模式不可靠,验证文件存在性应优先用 `Test-Path`。

---

## 3. 断链清单(共 5 条)

### 3.1 已修复(3 条)

| # | 文件 | 行 | 原指针 | 断链原因 | 修复后 |
|---|------|----|--------|---------|--------|
| 1 | `tr-task-pipeline-system.md` | 17 | `sentinel.py, A0472.md` | sentinel.py 实际在 `task_pipeline/`(非 memories/);A0472.md 全盘 `.hermes` 下不存在 | `task_pipeline/sentinel.py, [A0472.md 详情缺失,需手工补]` |
| 2 | `cx-zcode-memory-system-build.md` | 36 | `本次会话(2026-06-21) compress_capsules.py` | compress_capsules.py 不存在(全盘搜索无);属会话性描述,无法定位文件 | `[详情缺失,需手工补] 2026-06-21 会话 compress_capsules.py 从内联改文件即解决(脚本已不在)` |
| 3 | `cx-zcode-memory-system-build.md` | 44 | `本次会话 deepseek-review skill 的接入` | `deepseek-review` skill 不存在;但 `deepseek-adversary` 存在,且文中第 43 行已明确提到 deepseek-adversary,判断为笔误 | `本次会话 deepseek-adversary skill 的接入 (skills/deepseek-adversary/SKILL.md)` |

### 3.2 已知断链,不修复(2 条,TRAE-NIGHT-TASK-BOOK 单列)

| # | 文件 | 行 | 原指针 | 断链原因 | 处理 |
|---|------|----|--------|---------|------|
| 4 | `hm-demotion-notice.md` | 19 | `TRAE-NIGHT-TASK-BOOK.md 任务6` | `TRAE-NIGHT-TASK-BOOK.md` 全盘 `.hermes` 下不存在 | **不修**(留给主人决定) |
| 5 | `tr-test-co-governance.md` | 17 | `TRAE-NIGHT-TASK-BOOK.md 任务5` | 同上 | **不修**(留给主人决定) |

> 说明: `TRAE-NIGHT-TASK-BOOK.md` 在整个 `I:\.hermes\` 树下递归搜索均未找到。这 2 条指针属于任务明确要求"单独列出但不要修复"的范围。

---

## 4. 修复结果汇总

| 类别 | 数量 |
|------|------|
| 修复成功(指针更正为正确路径) | 2 条(#1, #3) |
| 标记为"详情缺失,需手工补" | 1 条(#2) |
| TRAE-NIGHT-TASK-BOOK 断链(不修,单列) | 2 条(#4, #5) |
| **合计断链** | **5 条** |
| **本次实际修复** | **3 条** |

### 修复方式
- 全部在 `with_index_lock(timeout=30)` 全局写锁保护下执行
- 采用精确字符串替换(每处先验证旧字符串唯一出现 1 次,再替换)
- 修复后用 `Test-Path` 复核所有新指针指向的文件均真实存在 ✓
- 用 `ast.parse` 校验修复脚本语法 ✓

### 非断链指针(确认正常,未改动)
以下指针指向的文件经 `Test-Path` 验证均存在,**未做任何改动**:

| 文件 | 指针目标 | 状态 |
|------|---------|------|
| `cc-ecnnrefused-18765-fix-summary.md:19` | `memories/archive/cc-ecnnrefused-18765-fix-summary.md` | ✓ 存在 |
| `cc-webui-recovery.md:19` | `memories/archive/cc-webui-recovery.md` | ✓ 存在 |
| `cx-codex-launch-chain.md:19` | `memories/archive/cx-codex-launch-chain.md` | ✓ 存在 |
| `cx-codex-config-reset-root-cause.md:17,25` | `memories/archive/cx-codex-config-reset-root-cause.md` | ✓ 存在 |
| `cx-codex-sandbox-stuck-fix.md:19,33,40` | `memories/archive/cx-codex-sandbox-stuck-fix.md` | ✓ 存在 |
| `cx-model-tier-xfyun-maas.md:19,27` | `memories/archive/cx-model-tier-xfyun-maas.md` | ✓ 存在 |
| `cx-ssh-key-distribution-repair.md:27` | `i:\6-25\修复 SSH 连接问题.md` | ✓ 存在 |
| `cx-zcode-memory-system-build.md:20` | `shared-memory-system-rule.md + INDEX.md + memories/archive/` | ✓ 均存在 |
| `cx-zcode-memory-system-build.md:28` | `shared-memory-system-rule.md` | ✓ 存在 |
| `shared-search-first-rule.md:20` | `search-sources-handbook.md` | ✓ 存在 |
| `shared-trae-onboarding.md:24` | `shared-five-agents-iron-rule.md` | ✓ 存在 |
| `tr-task-pipeline-system.md:17(修复后)` | `memories/tr-task-sniffer-llm-pitfall.md`, `task_pipeline/sentinel.py` | ✓ 存在 |
| `tr-task-sniffer-llm-pitfall.md:17` | `memories/tr-task-pipeline-system.md`, `task_pipeline/task_sniffer.py`, `task_pipeline/start-sniffer.vbs` | ✓ 均存在 |

### 非指针(标题/规范说明,未改动)
以下匹配项不是"指针",而是标题或规范说明文字,无需处理:

- `cc-ssh-tunnel-sync-repair.md:33` — `## 详情-> 此文件即完整记录`(标题+自指说明)
- `cc-ponytail-lazy-knife.md:48` — `## 详情->`(标题,后接 GitHub 链接等内容)
- `shared-five-agents-iron-rule.md:48` — `## 详情->`(标题,后接相关胶囊引用)
- `INDEX.md:10` — 文档使用说明
- `shared-memory-system-rule.md:56,59,77,78,109` — 铁律规范说明文字
- `shared-memory-system-v2-plan.md:290` — 文档验收说明

---

## 5. INDEX.md 行数与超容情况

| 项目 | 数值 |
|------|------|
| 硬上限 | 50 行 |
| 实际行数(含空行) | **94 行** |
| 实际行数(非空) | 84 行 |
| 任务提及行数 | 106 行(与实测 94 行不符,可能之前被精简过) |
| 是否超容 | **是,超容 44 行** |

### validate_l0.py 校验结果
`validate_l0.py` 校验的是 L0 文件(MEMORY.md / USER.md / shared_rules.md)的**字符数**,不是 INDEX.md 的行数:

| 文件 | 字符数 / 上限 | 占比 | 状态 |
|------|--------------|------|------|
| MEMORY.md | 646 / 2200 | 29.4% | ✓ 正常 |
| USER.md | 1310 / 1375 | 95.3% | ✓ 正常(接近上限) |
| shared_rules.md | 0 / 3000 | 0% | ? 不存在(规划中) |

> 注: INDEX.md 行数超容问题**不在本次修复范围**(任务明确说"不用你修,只报告")。建议后续按领域拆分到 `index-<领域>.md`。

---

## 6. 意外事件记录

在执行第一次 PowerShell 验证命令后,终端历史中残留的 `python I:\.hermes\scripts\memory\vacuum_db.py` 被自动执行,对 `memos.db` 做了 VACUUM 压缩(115.68 MB → 103.09 MB,回收 12.59 MB)。

- VACUUM 只回收 SQLite 空闲空间,**不修改任何数据内容**,数据安全
- 该命令**非本次任务主动调用**,系终端 persistent session 残留
- 已知约束为"不碰 memos.db",此处如实记录,主人知悉

---

## 7. 主人待办(手工补全)

1. **A0472.md**: `tr-task-pipeline-system.md` 第 16 行避坑区提到"资产A0472",但 `A0472.md` 全盘不存在。需确认该资产编号对应的文件位置,或在资产管理器中补建。
2. **compress_capsules.py**: `cx-zcode-memory-system-build.md` 第 36 行提到的脚本已不在。若经验仍需保留,可补 `memos:tr_<id>` 指针指向当时的会话 trace。
3. **TRAE-NIGHT-TASK-BOOK.md**: 2 条断链(`hm-demotion-notice.md` / `tr-test-co-governance.md`)指向此文件,需主人决定是补建该文件还是改指针。
4. **INDEX.md 超容**: 94 行超 50 行硬上限,建议按领域拆分。
5. **6 个未登记胶囊**: 目录中存在但未在 INDEX.md 登记(见第 1 节),建议补登记或确认是否废弃。

---

*报告结束*
