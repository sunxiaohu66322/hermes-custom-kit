#!/usr/bin/env python3
"""
重新整理思源笔记 - 用简单语言描述任务
"""

import urllib.request
import json
import http.cookiejar
from datetime import datetime
from collections import defaultdict

# 配置
MEMORY_API = "http://192.168.0.101:8791"
SIYUAN_URL = "http://192.168.0.101:6806"
SIYUAN_AUTH = "hermes2026"
NOTEBOOK_ID = "20260613163212-trptglx"

# 分类关键词
CATEGORY_KEYWORDS = {
    "电商": ["电商", "抖店", "抖音", "商品", "订单", "店铺", "直播", "带货", "选品", "上架", "发货", "售后", "客服", "运营"],
    "开发": ["开发", "代码", "编程", "接口", "部署", "版本", "发布", "修复", "功能", "系统", "程序", "脚本", "工具"],
    "运维": ["运维", "监控", "服务器", "配置", "服务", "重启", "日志", "备份", "恢复", "性能", "优化"],
    "调研": ["调研", "学习", "分析", "研究", "对比", "评估", "方案", "设计", "测试", "验证"]
}

# 需要过滤的噪音
NOISE_KEYWORDS = ["监控报告", "系统正常", "巡检结果", "task insight", "ai分析", "health check", "heartbeat"]


def fetch_memories(limit=1000):
    """获取所有记忆"""
    url = f"{MEMORY_API}/api/memories?limit={limit}"
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read())
        return data.get("memories", [])


def is_noise(title):
    """判断是否是噪音内容"""
    title_lower = (title or "").lower()
    for kw in NOISE_KEYWORDS:
        if kw in title_lower:
            return True
    return False


def categorize_memory(memory):
    """将记忆分类"""
    title = (memory.get("title", "") or "").lower()
    content = (memory.get("content", "") or "").lower()
    text = title + " " + content
    
    for category, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                return category
    
    return "其他"


def simplify_title(title):
    """简化标题，去掉专业术语"""
    if not title:
        return "未命名任务"
    
    # 去掉markdown格式
    title = title.replace("**", "").replace("#", "").replace("*", "")
    title = title.replace("📊", "").replace("✅", "").replace("🔴", "").replace("🟡", "")
    
    # 截取前50个字符
    if len(title) > 50:
        title = title[:50] + "..."
    
    return title.strip()


def format_timestamp(ts_human):
    """格式化时间戳"""
    if not ts_human:
        return "时间未知"
    # 只保留日期和时间
    parts = ts_human.split(" ")
    if len(parts) >= 2:
        return f"{parts[0]} {parts[1][:5]}"
    return ts_human


def generate_category_content(category, memories):
    """生成某个分类的内容"""
    # 按时间排序（最新在前）
    memories.sort(key=lambda m: m.get("timestamp_human", ""), reverse=True)
    
    # 去重（按标题）
    seen_titles = set()
    unique_memories = []
    for m in memories:
        title = simplify_title(m.get("title", ""))
        if title not in seen_titles and not is_noise(title):
            seen_titles.add(title)
            unique_memories.append(m)
    
    # 生成内容
    lines = []
    lines.append(f"# {category}")
    lines.append("")
    lines.append(f"**更新时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"**任务数量**: {len(unique_memories)}")
    lines.append("")
    lines.append("---")
    lines.append("")
    
    # 按时间分组
    by_date = defaultdict(list)
    for m in unique_memories:
        ts = format_timestamp(m.get("timestamp_human", ""))
        date = ts.split(" ")[0] if " " in ts else ts
        by_date[date].append(m)
    
    for date, items in sorted(by_date.items(), reverse=True)[:7]:  # 最近7天
        lines.append(f"## {date}")
        lines.append("")
        
        for m in items[:10]:  # 每天最多10条
            title = simplify_title(m.get("title", ""))
            ts = format_timestamp(m.get("timestamp_human", ""))
            content = (m.get("content", "") or "")[:100]
            content = content.replace("\n", " ").replace("**", "")
            
            lines.append(f"- **{title}**")
            lines.append(f"  - 时间: {ts}")
            if content:
                lines.append(f"  - 简述: {content}...")
            lines.append("")
        
        if len(items) > 10:
            lines.append(f"  ... 还有 {len(items) - 10} 项")
            lines.append("")
    
    return "\n".join(lines)


def update_siyuan(category, content):
    """更新思源笔记"""
    cookie_jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookie_jar))
    
    # 登录
    login_data = json.dumps({"authCode": SIYUAN_AUTH}).encode("utf-8")
    req = urllib.request.Request(
        f"{SIYUAN_URL}/api/system/loginAuth",
        data=login_data,
        headers={"Content-Type": "application/json"}
    )
    opener.open(req)
    
    # 查找文档ID
    list_data = json.dumps({"notebook": NOTEBOOK_ID, "path": "/"}).encode("utf-8")
    req = urllib.request.Request(
        f"{SIYUAN_URL}/api/filetree/listDocsByPath",
        data=list_data,
        headers={"Content-Type": "application/json"}
    )
    resp = opener.open(req)
    docs = json.loads(resp.read())
    
    doc_id = None
    for f in docs.get("data", {}).get("files", []):
        if f.get("name") == category:
            doc_id = f.get("id")
            break
    
    if doc_id:
        # 更新现有文档
        update_data = json.dumps({
            "id": doc_id,
            "markdown": content
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{SIYUAN_URL}/api/block/updateBlock",
            data=update_data,
            headers={"Content-Type": "application/json"}
        )
        resp = opener.open(req)
        result = json.loads(resp.read())
        return result.get("code") == 0
    else:
        # 创建新文档
        create_data = json.dumps({
            "notebook": NOTEBOOK_ID,
            "path": f"/{category}",
            "markdown": content
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{SIYUAN_URL}/api/filetree/createDocWithMd",
            data=create_data,
            headers={"Content-Type": "application/json"}
        )
        resp = opener.open(req)
        result = json.loads(resp.read())
        return result.get("code") == 0


def main():
    print("=" * 50)
    print("开始重新整理思源笔记...")
    print("=" * 50)
    
    # 1. 获取记忆
    print("\n1. 获取记忆数据...")
    memories = fetch_memories()
    print(f"   共获取 {len(memories)} 条记忆")
    
    # 2. 分类
    print("\n2. 分类记忆...")
    categorized = defaultdict(list)
    for m in memories:
        category = categorize_memory(m)
        categorized[category].append(m)
    
    for cat, items in categorized.items():
        print(f"   {cat}: {len(items)} 条")
    
    # 3. 生成内容并更新
    print("\n3. 生成内容并更新思源笔记...")
    for category in ["电商", "开发", "运维", "调研", "其他"]:
        items = categorized.get(category, [])
        if not items:
            print(f"   跳过 {category}（无数据）")
            continue
        
        print(f"   处理 {category}...")
        content = generate_category_content(category, items)
        
        success = update_siyuan(category, content)
        if success:
            print(f"   ✓ {category} 更新成功")
        else:
            print(f"   ✗ {category} 更新失败")
    
    # 4. 更新总览
    print("\n4. 生成总览...")
    overview_lines = []
    overview_lines.append("# 任务总览")
    overview_lines.append("")
    overview_lines.append(f"**更新时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    overview_lines.append("")
    overview_lines.append("---")
    overview_lines.append("")
    overview_lines.append("## 分类统计")
    overview_lines.append("")
    overview_lines.append("| 分类 | 数量 | 说明 |")
    overview_lines.append("|------|------|------|")
    
    descriptions = {
        "电商": "抖店、抖音、商品、订单等电商业务",
        "开发": "系统开发、功能实现、代码修复",
        "运维": "服务器监控、系统维护、配置管理",
        "调研": "技术调研、方案评估、学习记录",
        "其他": "其他杂项任务"
    }
    
    for cat in ["电商", "开发", "运维", "调研", "其他"]:
        count = len(categorized.get(cat, []))
        desc = descriptions.get(cat, "")
        overview_lines.append(f"| {cat} | {count} | {desc} |")
    
    overview_lines.append("")
    overview_lines.append("---")
    overview_lines.append("")
    overview_lines.append("## 快速导航")
    overview_lines.append("")
    overview_lines.append("- [电商](电商) - 抖店运营、商品管理")
    overview_lines.append("- [开发](开发) - 系统功能开发")
    overview_lines.append("- [运维](运维) - 服务器维护")
    overview_lines.append("- [调研](调研) - 技术调研学习")
    overview_lines.append("- [其他](其他) - 其他任务")
    
    overview_content = "\n".join(overview_lines)
    success = update_siyuan("总览", overview_content)
    if success:
        print("   ✓ 总览 更新成功")
    else:
        print("   ✗ 总览 更新失败")
    
    print("\n" + "=" * 50)
    print("整理完成！")
    print("=" * 50)


if __name__ == "__main__":
    main()
