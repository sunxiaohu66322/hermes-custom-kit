"""给 project_inventory.json 里的82个项目补元信息(中文名/用途/层级/保留建议)
生成 _项目元信息.json 放到 OBS 02-项目档案目录下"""
import json
from pathlib import Path

# 82个项目的元信息(按path索引)
META = {
    # === 核心AI/智能体系统 ===
    "I:\\全自动PDD采集解析_V2.7_po": ("拼多多自动采集工具V2.7", "拼多多商品数据自动采集解析工具", "core", "keep"),
    "I:\\xmind_asar": ("Xmind Asar解包项目", "Xmind思维导图软件的asar资源解包分析", "non_core", "review"),
    "I:\\.trae": ("TRaE工作区配置", "TRaE IDE的工作区配置和规则文件(六智能体之一)", "core", "keep"),
    "I:\\.hermes": ("Hermes主配置库", "Hermes Agent的主配置/记忆/脚本库(六智能体核心)", "core", "keep"),
    "I:\\.codex": ("Codex配置库", "Codex(墨工)的配置/历史/hooks", "core", "keep"),
    "I:\\.claude": ("Claude Code配置库", "Claude Code(鲁班)的配置/记忆/命令", "core", "keep"),
    "I:\\trae": ("TRaE桥接辅助", "TRaE IDE桥接相关辅助脚本", "non_core", "review"),
    "D:\\SimonApp\\everything-bridge": ("Everything搜索桥接", "Everything搜索引擎的MCP桥接", "core", "keep"),
    "D:\\SimonApp\\desktop": ("SimonApp桌面端", "SimonApp的PyQt桌面应用", "non_core", "review"),
    "I:\\skill-hub-manager": ("技能管理器桌面版", "Hermes技能库的可视化管理面板(Rust+Tauri)", "core", "keep"),
    "D:\\SimonApp\\core": ("SimonApp核心库", "SimonApp共享核心代码库", "core", "keep"),
    "D:\\SimonApp\\tools": ("SimonApp工具集", "SimonApp所有工具脚本合集(1253个文件)", "core", "keep"),
    "I:\\xmind_unpack99": ("Xmind解包99", "Xmind软件解包分析(第99次尝试)", "non_core", "review"),
    "I:\\tmp": ("I盘临时目录", "I盘根的临时文件目录", "non_core", "retire"),
    "I:\\xmind_verify_hook": ("Xmind验证Hook", "Xmind软件验证Hook研究", "non_core", "review"),
    "I:\\xmind_payment_analysis": ("Xmind付费分析", "Xmind软件付费机制分析", "non_core", "review"),
    "I:\\.obsidian-projects": ("废弃Obsidian项目库", "已废弃的Obsidian独立项目库(改用主库10-AI互动库)", "non_core", "retire"),
    "I:\\xmind_temp": ("Xmind临时文件", "Xmind分析过程的临时文件", "non_core", "retire"),
    "I:\\xmind_verify_current": ("Xmind当前验证", "Xmind当前验证版本", "non_core", "review"),
    "I:\\xmind_verify_all": ("Xmind全量验证", "Xmind全量版本验证", "non_core", "review"),
    "I:\\simonapp2": ("SimonApp2备份", "SimonApp的备份版本", "non_core", "review"),
    "I:\\xmind_inspect": ("Xmind检查工具", "Xmind软件结构检查工具", "non_core", "review"),
    "I:\\react-flow-demo": ("ReactFlow演示", "ReactFlow库的演示项目", "non_core", "retire"),
    "I:\\xmind_unpack2": ("Xmind解包2", "Xmind软件解包分析(第2次)", "non_core", "review"),
    "D:\\SimonApp\\apps\\mindflow": ("MindFlow思维流", "思维导图相关应用", "non_core", "review"),
    "I:\\codex_anthropic_home": ("Codex Anthropic主目录", "Codex的Anthropic API配置目录", "core", "keep"),
    "D:\\SimonApp\\apps\\ai-mindmap": ("AI思维导图应用", "AI生成思维导图的桌面应用", "non_core", "review"),
    "I:\\tools": ("I盘工具集", "I盘根的工具脚本", "non_core", "review"),
    "I:\\6-25": ("6月25日临时工作", "6月25日的临时工作目录", "non_core", "retire"),
    "/home/simon/SimonApp/port-registry/": ("端口注册表服务", "Y盘共享的端口注册中心", "core", "keep"),
    "D:\\SimonApp\\Ai_zhishiku": ("AI知识库", "AI知识库本地化项目", "non_core", "review"),
    "D:\\SimonApp\\douyin-downloader": ("抖音下载器V3.8", "开源抖音视频下载器V3.8维护版", "core", "keep"),
    "D:\\SimonApp\\deepseek_web_api": ("DeepSeek Web API", "DeepSeek网页版API封装", "core", "keep"),
    "D:\\SimonApp\\gemini_web_api": ("Gemini Web API", "Google Gemini网页版API封装", "core", "keep"),
    "D:\\SimonApp\\Scripts": ("SimonApp脚本集", "SimonApp的运维脚本集合", "core", "keep"),
    "D:\\SimonApp\\resize_tools": ("图片缩放工具", "图片批量缩放处理工具", "non_core", "review"),
    "D:\\SimonApp\\copyright_project": ("版权登记项目", "中国软件著作权登记材料生成", "non_core", "review"),
    "D:\\SimonApp\\SP-MCP": ("SP-MCP服务", "SP系列MCP服务封装", "core", "keep"),
    "D:\\SimonApp\\video-lecture-notes": ("视频讲座笔记工具", "视频讲座自动生成笔记", "non_core", "review"),
    "D:\\SimonApp\\test_mcp_site": ("MCP测试站点", "MCP服务测试站点", "non_core", "retire"),
    "D:\\SimonApp\\Molt": ("Molt机器人", "Molt客服机器人项目(TypeScript)", "non_core", "review"),
    "D:\\SimonApp\\chatall_frontend": ("ChatALL前端", "ChatALL多模型对话前端", "core", "keep"),
    "D:\\SimonApp\\chatall_backend": ("ChatALL后端", "ChatALL多模型对话后端", "core", "keep"),
    "D:\\SimonApp\\arena_local_bridge": ("Arena本地桥接", "AI Arena的本地桥接服务", "non_core", "review"),
    "D:\\SimonApp\\temp_video_sub": ("视频字幕临时项目", "视频字幕处理的临时项目", "non_core", "retire"),
    "D:\\SimonApp\\ai-arena": ("AI竞技场", "多AI模型竞技场前端(TypeScript)", "non_core", "review"),
    "D:\\SimonApp\\ai_apis": ("AI APIs集合", "多家AI厂商API统一封装", "core", "keep"),
    "D:\\SimonApp\\ChatALL": ("ChatALL主项目", "多AI模型聚合对话工具(主项目)", "core", "keep"),
    "D:\\SimonApp\\custom-manager": ("自定义 managers", "SimonApp自定义manager集合", "non_core", "review"),
    "D:\\SimonApp\\Writingway": ("Writingway写作助手", "AI辅助写作工具", "non_core", "review"),
    "D:\\SimonApp\\gemini-voyager": ("Gemini Voyager", "Gemini Voyager自动化代理", "non_core", "review"),
    "D:\\SimonApp\\agent-browser": ("Agent浏览器", "AI Agent专用浏览器", "core", "keep"),
    "D:\\SimonApp\\everything-claude-code": ("Everything for Claude Code", "Claude Code增强工具集", "core", "keep"),
    "D:\\SimonApp\\cutefiles": ("CuteFile文件共享", "CuteFile局域网文件共享服务(PHP)", "non_core", "review"),
    "D:\\SimonApp\\novel_toolkit": ("小说写作工具包", "AI辅助小说写作工具集", "non_core", "review"),
    "/home/simon/.hermes": ("Hermes主源码", "Hermes Agent主源码(备份)", "core", "keep"),
    "I:\\Hermes-Cloud-Agents": ("Hermes云端Agent", "Hermes云端Agent扩展", "core", "keep"),
    "/home/simon/.hermes-agents": ("Hermes Agent集合", "Hermes各种子Agent定义", "core", "keep"),
    "I:\\claude-code-src": ("Claude Code源码", "Claude Code CLI源码研究", "non_core", "review"),
    "D:\\SimonApp\\asset-sync": ("资产同步工具", "SimonApp资产同步到OBS的脚本", "non_core", "review"),
    "D:\\SimonApp\\image-server": ("图片服务器", "SimonApp图片资源服务器", "non_core", "review"),
    "/home/simon/SimonApp/novelforge/": ("小说锻造(101)", "101节点上的小说生成项目", "non_core", "review"),
    "/home/simon/SimonApp/workspace/": ("101工作区", "101节点的SimonApp工作区", "non_core", "review"),
    "/home/simon/SimonApp/PlotPilot/": ("PlotPilot情节编排", "101节点上的小说情节编排工具", "non_core", "review"),
    "D:\\SimonApp\\Launcher": ("SimonApp启动器", "SimonApp应用统一启动器", "core", "keep"),
    "D:\\SimonApp\\apps\\novel_writer_v2": ("小说写作V2", "AI辅助小说写作V2版本", "non_core", "review"),
    "/home/simon/SimonApp/api-probe-18792/": ("API探针服务", "101节点上18792端口的API探针", "non_core", "review"),
    "D:\\SimonApp\\个性化设定": ("个性化设定备份", "SimonApp的个性化配置备份", "non_core", "review"),
    "D:\\SimonApp\\temp_buzz": ("Temp Buzz项目", "临时Buzz项目", "non_core", "retire"),
    "D:\\SimonApp\\simonAppChatALL": ("SimonApp ChatALL", "SimonApp定制版ChatALL", "non_core", "review"),
    "D:\\SimonApp\\temp": ("SimonApp临时目录", "SimonApp根的临时文件", "non_core", "retire"),
    "D:\\SimonApp\\web": ("SimonApp Web端", "SimonApp的Web端代码", "non_core", "review"),
    "D:\\SimonApp\\tests": ("SimonApp测试集", "SimonApp所有项目的测试集合", "non_core", "review"),
    "D:\\SimonApp\\桌面快捷方式": ("桌面快捷方式管理", "桌面快捷方式批量管理脚本", "non_core", "review"),
    "D:\\SimonApp\\data_cleaning_module": ("数据清洗模块", "数据清洗Python模块", "non_core", "review"),
    "D:\\SimonApp\\memory_archive": ("记忆归档工具", "AI记忆系统归档工具", "core", "keep"),
    "D:\\SimonApp\\项目快捷入口": ("项目快捷入口", "SimonApp所有项目的快捷入口集合", "core", "keep"),
    "D:\\SimonApp\\桌面": ("桌面脚本", "桌面操作相关脚本", "non_core", "review"),
    "/home/simon/SimonApp/scripts/": ("101脚本集", "101节点SimonApp脚本集合", "non_core", "review"),
    "D:\\SimonApp\\.claude": ("SimonApp Claude配置", "SimonApp内的Claude Code项目级配置", "core", "keep"),
    "D:\\SimonApp\\apps\\aas_rpa": ("AAS RPA项目", "RPA自动化项目(休眠156天)", "non_core", "retire"),
    "D:\\SimonApp\\apps\\novel_writer": ("小说写作V1", "AI辅助小说写作V1(休眠167天)", "non_core", "retire"),
}


def main():
    inv_path = Path(r"/home/simon/.hermes\scripts\memory\project_inventory.json")
    inv = json.loads(inv_path.read_text(encoding="utf-8-sig"))

    out = {
        "_meta": {
            "description": "9123哨兵项目元信息——给82个项目补中文名/用途/层级/保留建议",
            "created": "2026-06-30",
            "maintainer": "TRaE",
            "audit_status": "self-audited",
            "source": "project_inventory.json + TRaE人工标注",
        },
        "projects": [],
        "_summary": {"total": 0, "core_count": 0, "non_core_count": 0, "keep_count": 0, "review_count": 0, "retire_count": 0},
    }

    missing = []
    for p in inv["projects"]:
        path = p["path"]
        if path in META:
            name_cn, purpose, tier, retention = META[path]
        else:
            missing.append(path)
            name_cn = path.split("\\")[-1] or path.split("/")[-1]
            purpose = "未知(待补)"
            tier = "non_core"
            retention = "review"

        out["projects"].append({
            "path": path,
            "name_cn": name_cn,
            "purpose": purpose,
            "tier": tier,
            "retention": retention,
            "language": p.get("language", "unknown"),
            "active": p.get("active", "unknown"),
            "codegraph_indexed": p.get("codegraph_indexed", False),
            "file_count": p.get("file_count", 0),
            "node": p.get("node", "unknown"),
            "last_modified": p.get("last_modified", "unknown"),
            "days_since_modified": p.get("days_since_modified", -1),
        })

        out["_summary"]["total"] += 1
        if tier == "core":
            out["_summary"]["core_count"] += 1
        else:
            out["_summary"]["non_core_count"] += 1
        if retention == "keep":
            out["_summary"]["keep_count"] += 1
        elif retention == "review":
            out["_summary"]["review_count"] += 1
        elif retention == "retire":
            out["_summary"]["retire_count"] += 1

    out_path = Path(r"G:\Users\Administrator\Documents\BaiduSyncdisk\obsidian\10-AI互动库\02-项目档案\_项目元信息.json")
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"✅ 已生成: {out_path}")
    print(f"总数: {out['_summary']['total']}")
    print(f"  core: {out['_summary']['core_count']}, non_core: {out['_summary']['non_core_count']}")
    print(f"  keep: {out['_summary']['keep_count']}, review: {out['_summary']['review_count']}, retire: {out['_summary']['retire_count']}")
    if missing:
        print(f"⚠️ 缺失元信息的path({len(missing)}):")
        for m in missing:
            print(f"  {m}")
    else:
        print("✅ 82个项目全部命中元信息")


if __name__ == "__main__":
    main()
