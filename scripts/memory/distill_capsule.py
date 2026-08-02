#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""distill_capsule.py — 经验胶囊骨架生成器

AI（或人）填空 → validate_capsule.py 校验 → mem_lock.py 原子写入。
不自动调 AI 提炼（那是 Memos policies 归纳器的职责）；本脚本只保证格式。

用法:
    python distill_capsule.py <关键词> [输出文件.md]
    python distill_capsule.py codex-sandbox-cleanup memories/cx-codex-sandbox.md

省略输出文件则打印到 stdout。
"""
import sys
from datetime import date

TEMPLATE = """\
---
name: {keyword}
description: <一句话场景描述>
created: {date}
decayType: derived
tags: []
---

## [{keyword}] <一句话场景描述>

- 触发: 碰到什么情况时读这条
- 判断: 一句话判断依据
- 行动: 该做什么（精确路径/命令用反引号 `code` 包裹）
- 避坑: 试过的无效方案
  - ❌ 方案A -> 失败原因
  - ❌ 方案B -> 失败原因
- 详情->: memos:tr_<trace_id> 或 相对memories/的文件路径

<!-- 提炼自 {date} 会话。单条<=500字节，超长请拆分或下沉详情层。 -->
<!-- decayType 可选: invariant(长期铁律,45天) | derived(短期手感,7天,默认) | decision(长期决定) | user-model(用户画像) | agent-model(AI画像) | lesson(短期教训) -->
"""


# decayType 选择指南(给填空的人看)
DECAY_TYPE_GUIDE = {
    "invariant": "长期铁律(如六智能体铁律、安全规范),45天半衰",
    "derived": "短期手感(默认),7天半衰,过期可归档",
    "decision": "长期决定(架构选型、技术栈选择),45天半衰",
    "user-model": "用户画像(主人偏好),21天半衰",
    "agent-model": "AI 画像(AI 行为模式),10天半衰",
    "lesson": "短期教训(踩坑),7天半衰,权重最低",
}


def main():
    if len(sys.argv) < 2:
        print("用法: python distill_capsule.py <关键词> [输出文件.md]",
              file=sys.stderr)
        return 2
    keyword = sys.argv[1]
    outfile = sys.argv[2] if len(sys.argv) > 2 else None
    capsule = TEMPLATE.format(keyword=keyword, date=date.today().isoformat())

    if outfile:
        from mem_lock import atomic_write
        atomic_write(outfile, capsule)
        print(f"已生成胶囊骨架: {outfile}")
        print(f"填空后请校验: python validate_capsule.py {outfile}")

        # 双写一条记录到 daily md(给主人按日期翻看的入口)
        # 失败不影响主流程(抄 OpenClaw mdMirror 设计)
        try:
            from daily_mirror import append_to_daily
            append_to_daily(keyword, "胶囊骨架已生成,待填空", "derived")
        except Exception as e:
            print(f"WARN: daily 双写失败(不影响胶囊): {e}", file=sys.stderr)
    else:
        sys.stdout.write(capsule)
    return 0


if __name__ == "__main__":
    sys.exit(main())
