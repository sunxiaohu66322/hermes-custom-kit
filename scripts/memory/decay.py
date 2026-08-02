#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""decay.py — 记忆胶囊衰减算法(抄 OpenClaw memoryReflection)

核心公式: weight = 1 / (1 + exp(k * (ageDays - midpointDays)))
- ageDays: 胶囊创建至今的天数
- midpointDays: 半衰期(过了这天 weight=0.5)
- k: 衰减陡峭度(越大淘汰越快)

6 种记忆类型对应 6 套参数(抄 OpenClaw reflection-item-store.ts:46-54):
  invariant  (长期铁律)    midpoint=45, k=0.22  → 慢慢过期,一个多月才半衰
  derived    (短期手感)    midpoint=7,  k=0.65  → 快速淘汰,一周半衰
  decision   (长期决定)    midpoint=45, k=0.25  → 和 invariant 类似
  user-model (用户画像)    midpoint=21, k=0.30  → 中期,3周半衰
  agent-model(AI 画像)     midpoint=10, k=0.35  → 短期,10天半衰
  lesson     (短期教训)    midpoint=7,  k=0.45  → 一周半衰,权重最低

用法:
  from decay import get_decay_score, DECAY_PROFILES
  weight, profile = get_decay_score("2026-06-01", "derived")
  # weight=0.x, profile={"midpointDays":7, "k":0.65, "baseWeight":1.0, ...}
"""
import math
from datetime import date, datetime
from pathlib import Path

# 6 类型参数表(抄 OpenClaw reflection-mapped-metadata.ts:38-41)
DECAY_PROFILES = {
    "invariant":   {"midpointDays": 45, "k": 0.22, "baseWeight": 1.10, "quality": 1.00, "desc": "长期铁律(如六智能体铁律)"},
    "derived":     {"midpointDays": 7,  "k": 0.65, "baseWeight": 1.00, "quality": 0.95, "desc": "短期手感(默认类型)"},
    "decision":    {"midpointDays": 45, "k": 0.25, "baseWeight": 1.10, "quality": 1.00, "desc": "长期决定(架构选型)"},
    "user-model":  {"midpointDays": 21, "k": 0.30, "baseWeight": 1.00, "quality": 0.95, "desc": "用户画像(主人偏好)"},
    "agent-model": {"midpointDays": 10, "k": 0.35, "baseWeight": 0.95, "quality": 0.93, "desc": "AI 画像(AI 行为模式)"},
    "lesson":      {"midpointDays": 7,  "k": 0.45, "baseWeight": 0.90, "quality": 0.90, "desc": "短期教训(踩坑)"},
}

DEFAULT_TYPE = "derived"  # 新胶囊默认类型
ARCHIVE_THRESHOLD = 0.2   # weight 低于此值 → 标记归档候选


def compute_logistic_decay(age_days: float, midpoint_days: float, k: float) -> float:
    """计算 logistic 衰减权重(抄 OpenClaw reflection-ranking.ts:12-25)

    公式: 1 / (1 + exp(k * (ageDays - midpointDays)))
    - age_days < midpoint_days → weight > 0.5(还在保质期)
    - age_days = midpoint_days → weight = 0.5(半衰点)
    - age_days > midpoint_days → weight < 0.5(过期中)
    """
    # 防溢出: exp 太大返回 0
    exponent = k * (age_days - midpoint_days)
    if exponent > 700:  # math.exp 上限
        return 0.0
    return 1.0 / (1.0 + math.exp(exponent))


def get_decay_score(created_date_str: str, decay_type: str = DEFAULT_TYPE,
                         hit_count: int = 0, last_hit_str: str = None):
    """根据创建日期、类型和使用频率算最终 weight

    参数:
        created_date_str: "YYYY-MM-DD" 格式
        decay_type: 6 类型之一
        hit_count: 被读取使用次数(0=从未使用)
        last_hit_str: 最近一次使用的日期 "YYYY-MM-DD" 格式

    返回:
        (weight, profile_dict)
        weight: 0.0-2.2 之间(最终分 = logistic × baseWeight × quality × usage_boost × recency_boost)
        profile: 用的参数表
    """
    if decay_type not in DECAY_PROFILES:
        decay_type = DEFAULT_TYPE
    profile = DECAY_PROFILES[decay_type]

    # 算天数
    try:
        created = datetime.strptime(created_date_str, "%Y-%m-%d").date()
    except ValueError:
        # 日期解析失败,给最大权重(不衰减,等人工查)
        return 1.0, profile
    age_days = (date.today() - created).days

    # 基础分 = logistic × baseWeight × quality
    logistic = compute_logistic_decay(age_days, profile["midpointDays"], profile["k"])
    base_weight = logistic * profile["baseWeight"] * profile["quality"]

    # v2.1: 使用频率加权 (hit_count越高weight越高,最多翻倍)
    usage_boost = 1.0 + min(hit_count, 10) * 0.1

    # v2.1: 近期使用保护 (7天内被使用过,额外×1.2)
    recency_boost = 1.0
    if last_hit_str:
        try:
            last_hit = datetime.strptime(last_hit_str, "%Y-%m-%d").date()
            days_since_hit = (date.today() - last_hit).days
            if 0 <= days_since_hit <= 7:
                recency_boost = 1.2
        except ValueError:
            pass

    weight = base_weight * usage_boost * recency_boost
    return weight, profile


def parse_capsule_frontmatter(capsule_path: Path):
    """从胶囊文件读 decayType, created 日期, hit_count, last_hit

    返回: (created_str, decay_type, hit_count, last_hit_str)
    """
    import re as _re
    content = capsule_path.read_text(encoding="utf-8")

    decay_type = DEFAULT_TYPE
    created = None
    hit_count = 0
    last_hit_str = None

    # 尝试解析 frontmatter (支持多种---格式)
    lines = content.split("\n")
    in_fm = False
    fm_end = -1
    dash_count = 0
    for i, line in enumerate(lines):
        stripped = line.strip().lstrip("\ufeff").strip()
        if stripped == "---":
            dash_count += 1
            if dash_count == 1:
                in_fm = True
            elif dash_count == 2:
                fm_end = i
                break

    if fm_end > 0:
        front = "\n".join(lines[1:fm_end])
        for line in front.split("\n"):
            if line.startswith("decayType:"):
                decay_type = line.split(":", 1)[1].strip().strip("'\"")
            elif line.startswith("created:"):
                created = line.split(":", 1)[1].strip()
            elif line.startswith("hit_count:"):
                try:
                    hit_count = int(line.split(":", 1)[1].strip())
                except ValueError:
                    pass
            elif line.startswith("last_hit:"):
                last_hit_str = line.split(":", 1)[1].strip()

    if not created:
        # 老格式: 从注释提取日期
        m = _re.search(r"提炼自 (\d{4}-\d{2}-\d{2})", content)
        if m:
            created = m.group(1)
        else:
            # 都没有,用文件修改时间
            mtime = datetime.fromtimestamp(capsule_path.stat().st_mtime).date()
            created = mtime.isoformat()

    return created, decay_type, hit_count, last_hit_str


def scan_capsules(memories_dir: Path):
    """扫所有胶囊,返回 [(path, created, decay_type, weight, profile), ...]

    v2.1: 不再跳过shared-文件,统一扫描但invariant类型永久豁免
    """
    results = []
    for md in memories_dir.glob("*.md"):
        # 跳过非胶囊文件
        if md.name in ("INDEX.md", "MEMORY.md", "USER.md"):
            continue
        if md.name.startswith("decay-report-"):
            continue
        try:
            created, decay_type, hit_count, last_hit_str = parse_capsule_frontmatter(md)
            weight, profile = get_decay_score(created, decay_type,
                                               hit_count=hit_count, last_hit_str=last_hit_str)
            # invariant 类型永久豁免归档（不管 weight 多低）
            if decay_type == "invariant":
                results.append((md, created, decay_type, 1.0, profile))
            else:
                results.append((md, created, decay_type, weight, profile))
        except Exception as e:
            print(f"WARN: 跳过 {md.name}: {e}")
    return results


if __name__ == "__main__":
    # 自测: 演示不同类型不同天数的 weight
    print("=== 衰减算法自测 ===")
    print(f"{'类型':<12} {'天数':<6} {'weight':<8} {'说明'}")
    print("-" * 60)
    for t in ["invariant", "derived", "lesson"]:
        for days in [1, 7, 30, 45, 100]:
            # 模拟 days 天前创建
            from datetime import timedelta
            fake_date = (date.today() - timedelta(days=days)).isoformat()
            w, p = get_decay_score(fake_date, t)
            status = "✅新鲜" if w > 0.5 else "⚠️半衰" if w > 0.2 else "🔴归档候选"
            print(f"{t:<12} {days:<6} {w:<8.3f} {status}")
    print()
    print(f"归档阈值: weight < {ARCHIVE_THRESHOLD}")
