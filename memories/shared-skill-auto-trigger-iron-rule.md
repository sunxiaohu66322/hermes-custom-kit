# 技能自动触发铁律（2026-08-01 主人指令）

## 核心原则

**所有 AI Agent 的技能必须自动触发，禁止要求用户手动调用。**

主人原话："agent 它的技能都要自动触发，而不是说让我去调用"

## 铁律

### 1. 禁止唤醒词
- ❌ 禁止在 SKILL.md / AGENTS.md / CLAUDE.md / SOUL.md 中写"用户说 XXX 时触发"
- ❌ 禁止要求用户说出技能名才使用
- ❌ 禁止问"你要用哪个技能？"
- ✅ Agent 收到任务后自行扫描技能目录、匹配 description、自动加载

### 2. 动态扫描（非静态表）
- 旧方式：在规则文件里写一个静态技能表（固定 N 个技能 + 固定触发条件）
- 新方式：Agent 执行 `ls <skills_dir>/` → 逐个读 SKILL.md description → 匹配则加载
- 原因：技能数量动态变化（当前 CC=63, Codex=205, Hermes=356），静态表永远滞后

### 3. 三平台统一判定流程

```
Agent 收到任务
  → Step 1: ls <skills_dir>/  获取所有技能名
  → Step 2: 逐个读 SKILL.md frontmatter description
  → Step 3: 判断 description 与当前任务的相关性
  → Step 4: 匹配到则读完整 SKILL.md，按其指引执行
  → Step 5: 可同时加载多个技能
```

### 4. 与 Harness 协议的关系
- Harness 协议判定的是"要不要走完整的新项目开发流程"
- 技能自动触发判定的是"用哪些技能来执行"
- 两者正交：走 Harness 时也会自动加载相关技能；不走 Harness 时也会自动加载技能

## 三平台落地

| 平台 | 自动触发指令位置 | 扫描目录 |
|------|-----------------|---------|
| Hermes | 系统提示词（已内置 skills_list + skill_view） | /mnt/i/.hermes/skills/ |
| Claude Code | CLAUDE.md §"Skills 自动触发系统" | ~/.claude/skills/ |
| Codex | AGENTS.md §"Skills 自动触发系统" | ~/.codex/skills/ |

## 验证

修改任何平台的技能触发逻辑后，必须检查：
- [ ] 规则文件中没有"用户说 XXX 时触发"的写法
- [ ] 规则文件中没有静态技能表（固定列表）
- [ ] 规则文件中有动态扫描指令（ls + 读 description）
- [ ] 规则文件中有禁止事项（3个❌ + 1个✅）
