#!/usr/bin/env python3
"""Archive failed-but-valuable projects to Asset Manager (port 8090)"""

import urllib.request
import json

API = "http://localhost:8090/api/assets"

assets = [
    {
        "name": "跨节点多模型自动路由方案",
        "cn_name": "鲁班跨节点多模型自动路由+Fallback",
        "category": "失败但有价值的案例",
        "description": "设计了一套Hermes调度中心方案：101鲁班一号(讯飞星码)优先处理代码任务，103鲁班三号(MIMO)作为fallback。包含任务分类、自动健康检测、熔断器降级。因实现复杂度和维护成本过高而放弃，改为手工调度。核心价值：任务分类策略和熔断器设计可复用。",
        "tags": ["luban", "multi-agent", "routing", "fallback", "abandoned"],
        "status": "archived",
        "source": "design",
        "host": "linux"
    },
    {
        "name": "Clawd AI Agent Framework",
        "cn_name": "Clawd AI智能体框架",
        "category": "失败但有价值的案例",
        "description": "早期AI智能体框架尝试，包含automation/code/customer-service/data-analytics/marketing/monitor/plugin-dev/product-mgmt/store-ops/writer共10个子模块。因架构过于分散、缺乏统一调度而放弃，核心思路融入Hermes+鲁班体系。",
        "tags": ["clawd", "agent", "framework", "abandoned"],
        "status": "archived",
        "source": "scan",
        "host": "windows"
    },
    {
        "name": "AI Arena - 多模型竞技场",
        "cn_name": "AI Arena多模型AI竞技场",
        "category": "失败但有价值的案例",
        "description": "Electron+React+TypeScript+Plasmo技术栈。Chrome插件为空壳，多平台并发功能未实现，完成度40%。暂停于2026-05-01。价值：多模型对比的前端交互设计可参考。",
        "tags": ["ai-arena", "electron", "react", "abandoned"],
        "status": "archived",
        "source": "scan",
        "host": "windows"
    },
    {
        "name": "Grok Mirror/Share",
        "cn_name": "Grok镜像与分享工具",
        "category": "失败但有价值的案例",
        "description": "xAI Grok的镜像和分享工具。因Grok API生态不成熟、用户需求不明确而放弃。价值：API镜像代理模式可复用。",
        "tags": ["grok", "xai", "mirror", "abandoned"],
        "status": "archived",
        "source": "scan",
        "host": "windows"
    },
    {
        "name": "ChatALL - 多模型聊天聚合",
        "cn_name": "ChatALL多模型聊天聚合",
        "category": "失败但有价值的案例",
        "description": "同时向多个AI发送问题并对比回答的工具。含backend和frontend。因Hermes体系成熟后不再需要独立工具而放弃。价值：多模型并行提问的UI设计可参考。",
        "tags": ["chatall", "multi-model", "chat", "abandoned"],
        "status": "archived",
        "source": "scan",
        "host": "windows"
    },
    {
        "name": "Claude Code Proxy",
        "cn_name": "Claude Code API代理",
        "category": "失败但有价值的案例",
        "description": "为Claude Code搭建的API代理层。因讯飞直连方案更简单可靠而放弃。价值：代理层的认证转发逻辑可作为其他API代理的参考。",
        "tags": ["claude-code", "proxy", "api", "abandoned"],
        "status": "archived",
        "source": "scan",
        "host": "windows"
    },
    {
        "name": "CodexPlusPlus",
        "cn_name": "Codex增强版",
        "category": "失败但有价值的案例",
        "description": "对OpenAI Codex的增强封装尝试。因Codex CLI原生功能已足够强大而放弃。价值：对Codex CLI的扩展思路可参考。",
        "tags": ["codex", "openai", "enhancement", "abandoned"],
        "status": "archived",
        "source": "scan",
        "host": "windows"
    },
    {
        "name": "OpenClaw Manager",
        "cn_name": "OpenClaw管理器",
        "category": "失败但有价值的案例",
        "description": "OpenClaw生态的管理工具。含多个agent配置(taizi/zhongshu/menxia/shangshu/libu等)。因OpenClaw生态未发展起来而放弃。价值：六部制agent分工设计有创意。",
        "tags": ["openclaw", "manager", "agent", "abandoned"],
        "status": "archived",
        "source": "scan",
        "host": "windows"
    },
    {
        "name": "CodePilot",
        "cn_name": "CodePilot代码导航",
        "category": "失败但有价值的案例",
        "description": "代码导航和辅助工具，有v0.29.1升级版本。因Claude Code和Cursor等工具功能更完善而放弃。价值：代码导航的交互设计可参考。",
        "tags": ["codepilot", "code-navigation", "abandoned"],
        "status": "archived",
        "source": "scan",
        "host": "windows"
    },
    {
        "name": "Antigravity Manager",
        "cn_name": "反重力管理器",
        "category": "失败但有价值的案例",
        "description": "项目管理工具尝试。因需求不明确、功能与现有工具重叠而放弃。价值：项目管理的自动化思路可参考。",
        "tags": ["antigravity", "project-management", "abandoned"],
        "status": "archived",
        "source": "scan",
        "host": "windows"
    },
]

success = 0
for a in assets:
    data = json.dumps(a).encode("utf-8")
    req = urllib.request.Request(API, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            result = json.loads(resp.read())
            print(f"OK {a['name']} -> {result.get('id', '?')}")
            success += 1
    except Exception as e:
        print(f"FAIL {a['name']}: {e}")

print(f"\nDone: {success}/{len(assets)} archived")
