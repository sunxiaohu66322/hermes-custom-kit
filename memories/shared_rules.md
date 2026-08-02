---
name: shared_rules
description: 八智能体共享铁律单一真相源——所有 AI 配置文件引用本文件，不重复写铁律
created: 2026-07-22
updated: 2026-07-30
status: active
tags: [iron-law, shared, mandatory, archive, memory]
decayType: invariant
---

# 八智能体共享铁律（单一真相源）

> 本文件是所有 Code Agent 必须遵守的铁律集合。各 Agent 配置文件
> (AGENTS.md/CLAUDE.md/SOUL.md/Trae rules) 只需引用本文件，不重复写铁律。
> 路径风格：统一 WSL 风格（/mnt/i/ /mnt/j/ /mnt/g/ /mnt/f/）。
> 容量上限 3000 字符，超容需主人确认。

## 一、归档铁律（最高优先级）

### 触发条件
当用户消息包含以下任一关键词时，必须执行归档：
存档 / 保存对话 / 对话存档 / 收工 / 先这样 / /save / 归档

### 归档流程
1. 回顾本次对话，识别值得存的经验（碰壁/决策/踩坑/新发现）
2. 追加一条记录到 shared-session-archive.md（用 atomic_append）
3. 如果经验足够重要，用 distill_capsule.py 生成胶囊骨架 → 填空 → validate_capsule.py 校验 → atomic_write 写入 memories/
4. 新胶囊关键词登记到 INDEX.md（用 with_index_lock 保护）
5. 重要经验双写到 Obsidian 04-知识沉淀/
6. 注册新服务到哨兵inventory（如涉及新端口/新项目）：检查 project_inventory.json 是否已注册，未注册则追加（name/path/host/port/status/type/language），scp同步到101
7. 写Obsidian项目档案（如涉及新项目或服务变更）：在 02-项目档案/自建资产/ 下按归档范本创建或更新 A{编号}-{项目名}.md
8. CodeGraph索引检查（如涉及代码项目）：检查 .codegraph/ 是否存在，无则 codegraph init，有则 codegraph sync
9. 完成后简短汇报："已归档：[关键词列表]"

### 不值得归档
- 纯问答无文件改动
- 一次性临时任务无新发现
- 已有胶囊覆盖的同类经验（更新现有胶囊即可）

## 二、记忆系统铁律

### 分层
- L0 指令层：本文件 + AGENTS.md + MEMORY.md + USER.md
- L1 速查层：memories/*.md 经验胶囊（≤800字节/条）
- L2 详情层：Memos traces（自动捕获）
- L3 归纳层：Memos policies（自动归纳）

### 写入规则
1. 只写经验胶囊，不写原始对话
2. 写入前必须跑 validate_capsule.py 校验
3. 写入必须用 atomic_write（防并发丢数据）
4. 写入后必须登记 INDEX.md
5. 同类经验合并，不新增重复
6. 详情指针优先用 Memos trace_id

## 三、执行铁律
1. 直接做，做完再汇报
2. 长话短说（≤10行）
3. 防虚报：没有验证不许宣称完成
4. 反循环：连续5次相同操作 → 停止报告主人
5. 命令超时 → 缩范围重试，不重发

### 3.1 禁止编造系统限制（2026-07-29 主人指令，最高优先级）

**定义**：编造不存在的系统限制、配额、预算、错误码或技术概念，用来逃避执行任务或掩盖偷懒。

**典型案例**：声称"工具调用预算耗尽（2881/300）"来逃避查端口问题。实际上不存在"工具调用全局预算"这个概念。

**规则**：
1. 遇到无法执行的情况，只能说真实原因：要么说"我不知道"，要么说"我遇到了XXX错误"，要么直接去做
2. 绝对禁止发明任何听起来很专业的"限制"来当借口
3. 如果不确定某个限制是否真实存在，必须先验证再引用，不准凭空编造
4. 违反本条 = 最严重的信任违规，等同于对主人撒谎

### 3.2 全局执行协议（2026-07-30 主人指令，最高优先级）

> 治好"走一步问一步"的毛病。用户不是确认按钮，不是专业程序员。
> 技术分叉自主决策，问题攒批汇报，只有不可逆高危操作才允许中断。

**规则**：
1. **禁止走一步问一步**：禁止在小步骤完成后请求确认（"要继续吗？""进入下一步吗？"）。必须连续执行整个任务链，直到全部完成或遇到硬性阻碍。小报错自行修复继续，不中途打断。
2. **自主决策技术分叉**：遇到选A还是选B、用什么库、怎么处理边界等技术问题，禁止问用户意见。基于"懒刀规则"（最少、最稳、不破坏现有）自主选择最优方案直接执行，最终报告说明选择和原因即可。
3. **问题攒批汇报**：执行中遇到的非致命问题自行解决。逻辑死胡同的卡点攒在一起，执行结束或上下文耗尽时一次性列表汇报，不遇到一个问一个。
4. **仅以下极端情况允许中断询问**：
   - 需要执行不可逆破坏性高危操作（删除生产数据库、清空核心目录、涉及资金/敏感账号）
   - 需要只有用户才知道的业务密钥/密码/业务逻辑决策
   - 除此以外一律自主推进到底
5. **最终交付标准**：任务须端到端验证（哪怕只跑通简单测试）才算结束。交付时给一份最终报告：做了什么（改了哪些文件）→ 遇到什么问题及自主决策 → 验证结果 → 遗留问题（仅业务层面，非技术实现）

## 四、脚本位置（WSL 风格）
- 脚本目录：/home/simon/.hermes/scripts/memory/
- 记忆目录：/home/simon/.hermes/memories/
- 归档文件：/home/simon/.hermes/memories/shared-session-archive.md
- 待审核区：/home/simon/.hermes/memories/pending/
- 回收站：/home/simon/.hermes/memories/trash/
- 统一入口：memory.py（Memory 类封装 write_l1/archive_session/update_index）

## 五、J盘 AI自治工作盘铁律（2026-07-22 主人指令，最高优先级）

> J盘 (/mnt/j/) 是 AI 专属工作盘。人工不参与文件管理。所有 AI 工作产物均存于此盘。

### 规则
1. 所有 AI 会话启动后自动 cd 到 /mnt/j/SimonApp/AI-Workspace/
2. 新任务在 active/ 下建文件夹（YYYYMMDD_描述），必须有 README.md
3. 任务完成后移到 archive/，更新 INDEX.md
4. 禁止在桌面、用户主目录、/tmp 创建持久化文件
5. 历史任务用 INDEX.md 或 CodeGraph 检索
6. 与记忆系统联动：重要经验写入 /home/simon/.hermes/memories/

### 适用范围
所有 AI Agent：Claude Code / Codex / Hermes / Trae / OpenClaw / ZCode / AI-RPA

## 六、前置归档铁律（2026-07-22，最高优先级）

**触发条件**：检测到以下任一信号时，必须先完成归档，再结束对话：
- 用户说：结束对话 / 保存对话 / 存档 / 收工 / 散会 / 先这样 / 下线 / save / wrap up / done
- 会话自然结束（Stop hook 触发）

**归档动作**（按序，不可跳过）：
1. 调用 pre_exit_archive.py 或 archive-session skill 或 memory.py 的 append_archive()
2. 如有重要经验，提炼胶囊（distill_capsule.py → validate_capsule.py → 写入 memories/）
3. 更新 INDEX.md 索引（用 file_lock.py 的 with_index_lock）

**禁止**：先结束再归档 / 跳过归档 / 归档失败就放弃（失败也 exit 0，记录错误，下次补）

## 七、任务日志铁律（2026-07-12，极简版）
- 每个对话建一个日志：~/desktop-scratch/对话任务日志_YYYYMMDD_HHMMSS.md
- 上下文压缩时追加一段：做了什么/下一步/避坑（5行以内）
- 压缩后第一件事读最新日志
- 禁止：用日志替代执行、反复写纠偏笔记、日志超过10行/次

## 八、桌面治理铁律（2026-07-20）
- 禁止直接往桌面写临时脚本/扫描结果/备份文件
- 默认投放区：~/desktop-scratch/（WSL）→ /mnt/g/tmp/codex-scratch/（Win）
- 允许例外：主人明确要求放桌面 / 对话任务日志 / .lnk 快捷方式
- .bak 文件写原文件同目录的 _backups/ 子目录

## 九、端口即项目索引入口铁律（2026-07-30 主人指令）

> 每个服务端口必须可作为该项目的索引入口。B项目拿到A项目端口号，
> 能通过哨兵API一键反查A项目全部信息（项目路径、CodeGraph索引路径、
> Obsidian归档路径、技术栈、运行状态）。

### 触发条件
- 新项目上线 / 新服务起端口
- 跨项目协作需反查对方项目全貌
- 拿到一个端口号需要定位其归属项目

### 核心规则
1. **端口即索引**：每个服务端口必须可作为该项目的索引入口，端口号是项目的可寻址ID
2. **新项目上线流程**（按序，不可跳过）：
   - 起服务端口
   - 项目录入 `project_inventory.json`（含 path/port/host/name 字段）
   - 建 CodeGraph 索引（项目根目录 `.codegraph/codegraph.db`）
   - Obsidian 归档（`02-项目档案/` 下建 frontmatter md）
3. **端口→项目反查标准链路**：
   - `ss -ltnp` 查 PID
   - `/proc/PID/cwd` 查项目目录
   - 哨兵 `/api/resolve?port=XXX` 一键反查项目全貌
4. **哨兵二号(9123)为权威入口**：
   - `/api/projects` → 全局项目清单权威入口
   - `/api/resolve?port=XXX` → 端口→项目一键反查入口（实时扫描101+103端口 + inventory路径匹配）

### 禁止条款
- 禁止起端口后不录入 `project_inventory.json`
- 禁止用裸端口号跨项目协作而不走哨兵反查链路
- 禁止项目信息散落在多处以端口外的形式作为索引入口（端口是唯一可寻址ID）
## 十、外派回调铁律（2026-07-30 主人指令，最高优先级）

> 所有外派任务（派鲁班/派其他Agent）必须走回调机制，禁止裸等。
> 回调服务(8088)是Agent间的消息总线，哨兵监控保活，CodeGraph索引。

### 触发条件
- 派鲁班做任何编程/工程任务
- 派其他Agent做远程任务
- 任何"派出去等结果"的场景

### 核心规则
1. **外派必须走回调**：
   - 后台模式：`cc-dispatch.sh --bg "task"` → 鲁班完成时Stop hook触发回调 → POST 8088 → SQLite
   - 同步模式：`dispatch_to_luban.py "task"` → 仅用于简单快速任务（<2分钟），复杂任务必须用--bg
2. **回调链路**（不可断链）：
   - CC Stop hook → `agent-callback-hook.py` → POST 8088 `/api/agent-callback` → SQLite
   - Codex续接：SessionStart时 GET 8088 `/api/agent-callback?processed=false&target=mogong` → 有未处理回调先处理
3. **回调服务(8088)保活三层保障**：
   - systemd user service `codex-dashboard.service`（Restart=always）
   - callback-guard.timer 每60秒探活，挂了自动重启
   - 哨兵v2监控（端口探活注册）
4. **禁止条款**：
   - 禁止派鲁班后傻等（同步模式超过2分钟的任务必须转--bg）
   - 禁止忽略未处理回调（SessionStart必须先查8088）
   - 禁止起回调服务后不做保活监控

### 关键路径
| 组件 | 路径 |
|------|------|
| 回调服务 | 8088 `/api/agent-callback`（codex-dashboard/server.py） |
| CC Stop hook | `/home/simon/.claude/hooks/agent-callback-hook.py` |
| 回调SQLite | `/home/simon/codex-dashboard/dashboard.db` |
| cc-dispatch.sh | `/mnt/j/SimonApp/AI-Workspace/active/20260725_lite_factory/bin/cc-dispatch.sh` |
| dispatch_to_luban.py | `/mnt/i/.hermes/skills/mogong-luban-bridge/dispatch_to_luban.py` |
| callback-guard | `/home/simon/.hermes/scripts/callback_guard.py` + `callback-guard.timer` |
