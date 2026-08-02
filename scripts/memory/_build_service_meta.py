"""生成服务元信息JSON到OBS目录"""
import json
from pathlib import Path

data = {
    "_meta": {
        "description": "9123哨兵服务元信息——给27个服务补中文名/用途/位置/核心等级，让主人能筛选保留/下线",
        "created": "2026-06-30",
        "maintainer": "TRaE",
        "audit_status": "self-audited"
    },
    "services": [
        {"id": "资产管理器", "name_cn": "电子资产管理器 v3.0", "purpose": "登记三台机器的硬件/软件/技能资产，给AI查硬件配置用", "location": "101节点 :8090", "tier": "non_core", "tier_reason": "已标记为过期资产，主人有下线意向", "retention": "review", "retention_reason": "主人2026-06-28说8090资产库已不用，归档到OBS数据库"},
        {"id": "记忆管家", "name_cn": "记忆管家服务", "purpose": "AI记忆系统的日常运维——校验胶囊格式、压缩旧记忆、归档过期条目", "location": "101节点 :8791", "tier": "core", "tier_reason": "记忆系统是AI共治的基础，挂了=所有AI失忆", "retention": "keep", "retention_reason": "主人多次强调记忆系统重要性"},
        {"id": "Hermes Gateway", "name_cn": "Hermes AI总网关", "purpose": "所有AI对话的总入口，分发任务到鲁班/墨工/OpenClaw等子Agent", "location": "101节点 systemd服务 hermes-gateway", "tier": "core", "tier_reason": "挂了=所有AI对话中断", "retention": "keep", "retention_reason": "六智能体共治核心"},
        {"id": "Cockpit控制台", "name_cn": "Cockpit Web管理面板", "purpose": "Linux图形化管理Web面板，浏览器看系统状态/服务/日志", "location": "101节点 :9090", "tier": "non_core", "tier_reason": "辅助管理工具，命令行能替代", "retention": "review", "retention_reason": "偶尔用，可下线省内存"},
        {"id": "PCP采集器", "name_cn": "PCP性能数据采集器", "purpose": "采集系统性能指标(CPU/内存/磁盘IO)，给pmlogger/pmie用", "location": "101节点 systemd服务 pmcd", "tier": "non_core", "tier_reason": "性能监控开销大，9123哨兵已有resource_monitor替代", "retention": "review", "retention_reason": "和9123哨兵功能重叠，可下线"},
        {"id": "PCP推理引擎", "name_cn": "PCP性能推理引擎", "purpose": "根据PCP采集的数据做阈值告警推理", "location": "101节点 systemd服务 pmie", "tier": "non_core", "tier_reason": "依赖pmcd，且9123哨兵已接管告警", "retention": "review", "retention_reason": "和9123哨兵功能重叠"},
        {"id": "PCP日志器", "name_cn": "PCP性能日志记录器", "purpose": "把PCP采集的性能数据写日志归档", "location": "101节点 systemd服务 pmlogger", "tier": "non_core", "tier_reason": "依赖pmcd，长期吃磁盘", "retention": "review", "retention_reason": "和9123哨兵功能重叠"},
        {"id": "PCP代理", "name_cn": "PCP性能代理", "purpose": "PCP的Web查询代理，给外部访问性能数据用", "location": "101节点 systemd服务 pmproxy", "tier": "non_core", "tier_reason": "依赖pmcd，没人查询", "retention": "review", "retention_reason": "和9123哨兵功能重叠"},
        {"id": "Claude Code编程助手", "name_cn": "鲁班(Claude Code CLI)", "purpose": "六智能体之一的鲁班，负责复杂代码、架构设计、算法实现", "location": "103节点 进程 claude", "tier": "core", "tier_reason": "六智能体核心成员，写代码主力", "retention": "keep", "retention_reason": "主人指定鲁班接9123哨兵自动维修"},
        {"id": "Hermes Web UI", "name_cn": "Hermes主Web界面", "purpose": "Hermes任务管理的Web前端，主人通过浏览器下发任务/查历史", "location": "101节点 :8648", "tier": "core", "tier_reason": "主人日常操作Hermes的入口", "retention": "keep", "retention_reason": "主人主用界面"},
        {"id": "Cloudflare隧道", "name_cn": "Cloudflare内网穿透隧道", "purpose": "把101/103的内网服务通过Cloudflare暴露到公网，外网访问用", "location": "101节点 systemd服务 cloudflared", "tier": "core", "tier_reason": "外网访问唯一入口，挂了=出门没法远程", "retention": "keep", "retention_reason": "远程办公必需"},
        {"id": "Hermes Web UI (101)", "name_cn": "Hermes Web UI 101镜像", "purpose": "Hermes Web UI在101的备份实例，主Web UI挂时备用", "location": "101节点 :9119", "tier": "core", "tier_reason": "灾备节点", "retention": "keep", "retention_reason": "103挂时还能通过101操作Hermes"},
        {"id": "Mihomo代理", "name_cn": "Mihomo科学上网代理", "purpose": "Linux节点的Clash系代理，访问GitHub/OpenAI等被墙服务用", "location": "101节点 systemd服务 mihomo", "tier": "non_core", "tier_reason": "依赖网络环境，103节点有独立代理", "retention": "review", "retention_reason": "看主人是否还需要在101上科学上网"},
        {"id": "Nginx", "name_cn": "Nginx Web服务器", "purpose": "101节点的Web反代，挂载多个站点和服务入口", "location": "101节点 systemd服务 nginx", "tier": "non_core", "tier_reason": "看主人是否还在用Nginx反代", "retention": "review", "retention_reason": "需主人确认哪些站点还在用"},
        {"id": "Redis", "name_cn": "Redis内存数据库", "purpose": "Hermes/任务线系统等服务的缓存和消息队列后端", "location": "101节点 进程 redis-server", "tier": "core", "tier_reason": "Hermes等核心服务依赖Redis", "retention": "keep", "retention_reason": "Redis是Hermes必需"},
        {"id": "Skills Manager", "name_cn": "技能管理器面板", "purpose": "管理Hermes技能库的Web面板，添加/编辑/分发技能", "location": "103节点 :8096", "tier": "core", "tier_reason": "主人管理Hermes技能的入口", "retention": "keep", "retention_reason": "技能管理日常用"},
        {"id": "存档系统", "name_cn": "Hermes存档系统", "purpose": "Hermes对话历史归档系统，把旧会话打包存档供检索", "location": "101节点 :19012", "tier": "core", "tier_reason": "AI历史查询依赖", "retention": "keep", "retention_reason": "记忆系统一部分"},
        {"id": "端口管理器", "name_cn": "PORT_GUARD端口防火墙", "purpose": "iptables防火墙白名单，阻止未授权端口被外部访问", "location": "101节点 :18801", "tier": "core", "tier_reason": "服务器安全防线", "retention": "keep", "retention_reason": "防黑防漏"},
        {"id": "xunfei-proxy", "name_cn": "讯飞API代理", "purpose": "讯飞MaaS API的反代，给Claude Code/OpenClaw等AI统一提供模型", "location": "101节点 进程 xunfei-proxy.py", "tier": "core", "tier_reason": "Coding Agent默认模型走讯飞，挂了=AI用不了模型", "retention": "keep", "retention_reason": "六智能体模型源"},
        {"id": "CuteFile局域网共享", "name_cn": "CuteFile局域网文件共享", "purpose": "103节点的局域网文件分享服务，给手机/平板访问文件用", "location": "103节点 :8080", "tier": "non_core", "tier_reason": "看主人是否还在用", "retention": "review", "retention_reason": "可被Samba替代"},
        {"id": "SSH隧道保活 (hermes-mcp-tunnel)", "name_cn": "Hermes MCP SSH隧道保活", "purpose": "维持101→103的SSH隧道，Hermes跨节点调用MCP服务依赖此隧道", "location": "101节点 进程 ssh.*192.168.0.103.*19120", "tier": "core", "tier_reason": "跨节点AI通信管道", "retention": "keep", "retention_reason": "Hermes多节点架构必需"},
        {"id": "Hermes双节点同步 (hermes-sync)", "name_cn": "Hermes双节点数据同步", "purpose": "101和103之间的Hermes配置/数据双向同步", "location": "101节点 进程 sync_daemon.py", "tier": "core", "tier_reason": "保证101/103数据一致", "retention": "keep", "retention_reason": "灾备一致性必需"},
        {"id": "103 SSH Server (sshd)", "name_cn": "103节点SSH服务探测", "purpose": "从101主动探测103的SSH是否可用", "location": "101→103命令探测", "tier": "core", "tier_reason": "跨节点运维通道", "retention": "keep", "retention_reason": "运维必需"},
        {"id": "102 SSH Server (sshd)", "name_cn": "102节点SSH服务探测", "purpose": "从101主动探测102的SSH是否可用", "location": "101→102命令探测", "tier": "non_core", "tier_reason": "102是备用节点，使用频率低", "retention": "review", "retention_reason": "看102是否还需要远程管理"},
        {"id": "102 摄像头服务 (camera_https)", "name_cn": "102摄像头HTTPS服务", "purpose": "102节点上跑的摄像头Web服务，HTTPS方式访问", "location": "101→102:8443命令探测", "tier": "non_core", "tier_reason": "看主人是否还在用102摄像头", "retention": "review", "retention_reason": "可能已废弃"},
        {"id": "102 Tabbit进程", "name_cn": "102 Tabbit进程", "purpose": "102节点上跑的Tabbit应用进程", "location": "102节点 进程 Tabbit", "tier": "non_core", "tier_reason": "看主人是否还在用Tabbit", "retention": "review", "retention_reason": "用途不明，需主人确认"},
        {"id": "TRaE桥接守护进程", "name_cn": "TRaE桥接守护进程", "purpose": "103上TRaE IDE的桥接守护进程，给AI提供工具调用通道", "location": "101→103命令探测", "tier": "core", "tier_reason": "TRaE是六智能体之一", "retention": "keep", "retention_reason": "AI工具调用通道"}
    ],
    "_summary": {
        "total": 27,
        "core_count": 15,
        "non_core_count": 12,
        "keep_count": 15,
        "review_count": 12,
        "retire_candidates": ["资产管理器"],
        "note": "review状态的需要主人确认是否保留；retire_candidates是明确要下线的"
    }
}

out_path = Path(r"G:\Users\Administrator\Documents\BaiduSyncdisk\obsidian\10-AI互动库\03-服务监控\_服务元信息.json")
out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"✅ 已写入: {out_path}")
print(f"   大小: {out_path.stat().st_size} 字节")
print(f"   服务数: {data['_summary']['total']}, core={data['_summary']['core_count']}, non_core={data['_summary']['non_core_count']}")
