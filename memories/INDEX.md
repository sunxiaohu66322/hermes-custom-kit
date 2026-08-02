---
name: memories-index
description: 记忆胶囊与铁律文件索引（多智能体共治版）
created: 2026-06-22
updated: 2026-06-23
---

# L1 经验索引（速查）

## ⚠️ 已废弃：哨兵一号(9120)

哨兵一号已于 2026-07-05 关闭，哨兵二号(9123)为唯一正式哨兵。
以下 `archive-` 前缀的胶囊为一号历史经验，保留供参考，不再活跃使用。
一号的采集层已整合到二号(monitor.db + 后台采集线程)。
铁律与探活经验已迁移到二号专属胶囊：
- `tr-sentinel-v2-restart-gateway-iron-rule.md`（不杀 gateway 铁律）
- `tr-course-correct-budget-block-fix.md`（course-correct exceeded 不 block 只通知,死循环2868/300仍跑;fix在__init__.py exceeded 分支补 return block, 2026-07-14）

> AI 遇到问题时：扫本表关键词 → 加载对应胶囊 → 不够再顺「详情->」下钻。
> 索引硬上限 50 行，超过按领域拆到 `index-<领域>.md`。
> 2026-06-21 更新：六智能体铁律（原五，纳入 TRaE/Carry）。TRaE 无全局文件，靠工作区 .trae/rules/。
> 2026-06-23 更新：多智能体记忆共治部署，OpenClaw记忆合并到I盘。完整规则见 `shared-memory-system-rule.md`。
> 2026-06-30 更新：主人强加——所有 AI 会话开始**必须用 Read 工具**加载本文件 + `shared-ssh-machines.md`，不要再问主人 SSH 密码！
> 完整规则见 `shared-memory-system-rule.md`。

## ⚠️ SSH 凭证速查（2026-06-30 主人强加，必读！）

**所有 AI 会话开始必须读**：`I:\.hermes\memories\shared-ssh-machines.md`

- 101 (Ubuntu): `ssh simon@192.168.0.101` 密码 `123456`（103 已配 id_rsa 免密）
- 102 (Windows): `ssh Administrator@192.168.0.102`
- 103 (本机): 当前所有 AI 运行的节点

**不要再问主人 SSH 密码！** 凭证已存记忆库，直接用。

## 按领域分类

### Codex 桌面版
| 关键词 | 场景 | 文件 |
|--------|------|------|

### Claude Code
| 关键词 | 场景 | 文件 |
|--------|------|------|
| cc-bridge-18765 | ECONNREFUSED 127.0.0.1:18765 | cc-ecnnrefused-18765-fix-summary.md |
| webui-recovery | WebUI白屏/崩溃恢复 | cc-webui-recovery.md |
| 六智能体铁律 | 一做六份，设定必须同步6个（含TRaE/Carry(泰拉-TR)） | shared-five-agents-iron-rule.md |
| trae-onboarding | TRaE(泰拉/TR)规则注入机制与差异 | shared-trae-onboarding.md |
| search-first | 先搜再做11渠道(含HuggingFace/国内平台)，避免重复造轮子 | shared-search-first-rule.md |

### 模型与网关
| 关键词 | 场景 | 文件 |
|--------|------|------|
| model-tier | 讯飞MaaS模型分层 | cx-model-tier-xfyun-maas.md |
| gateway-restart | 改.env后重启Gateway | cx-model-tier-xfyun-maas.md |
| model-switch | 模型切换主备 | cx-model-switch-xfyun1-primary.md |
| ccswitch-streamfix | ccswitch流式断流收尾+看门狗V3尊重retry-after | ccswitch-stream-fix-and-v3-retryafter-20260729.md |

### PowerShell / Windows
| 关键词 | 场景 | 文件 |
|--------|------|------|
| **win-script-encoding-iron** | **写bat/vbs/ps1前必过的编码铁律:ASCII优先,中文用码点拼,bat/vbs=GBK,ps1=UTF-8BOM,桌面硬编码G盘** | shared-windows-script-encoding-iron-rule.md |

### Trae CN 自动化
| 关键词 | 场景 | 文件 |
|--------|------|------|

### 基础设施
| 关键词 | 场景 | 文件 |
|--------|------|------|
| hermes-deploy | Hermes部署架构（主103+备101） | shared-hermes-deployment.md |
| obsidian-vault | Obsidian数据库位置+互动库结构 | shared-obsidian-vault.md |

### 抖音流水线
| 关键词 | 场景 | 文件 |
|--------|------|------|

### 任务线整理系统
| 关键词 | 场景 | 文件 |
|--------|------|------|

### 规则与铁律（非胶囊，直接读）
| 关键词 | 内容 | 文件 |
|--------|------|------|
| iron-rules | 六智能体通用核心铁律——精简优先、出谋划策、拒绝过度设计 | shared-iron-rules.md |
| parallel-subagent | 并行派发铁律—Codex/CC内部尽量多派sub-agent并行(CLI/Desktop/ACP/Ubuntu VM通用) | shared-parallel-subagent-iron-rule.md |
| scrapling | 共享爬虫框架(自适应解析+反爬绕过+Spider+MCP) 103已装venv | shared-scrapling-library.md |
| memory-rule | 记忆系统铁律 | shared-memory-system-rule.md |
| workflow | 工作流程规则 | shared-workflow-rules.md |
| user-profile | 主人画像 | shared-user-profile.md |
| ssh-machines | 三台SSH拓扑 | shared-ssh-machines.md |
| error-log | 错误日志规范 | shared-error-log.md |
| session-archive | 会话归档规则 |\n| agent-roster | 8个Code Agent正确分类 | shared-code-agent-roster.md | shared-session-archive-rule.md |
| skill-budget | 技能预算规则 | shared-skill-budget-rule.md |
| thinking-stage-disambiguation | 思考阶段消歧(防念经)—铁律1/2仅限输出阶段,thinking禁念"直接做";8智能体已同步(2026-07-19) | shared-thinking-stage-disambiguation-iron-rule.md |

### Hermes 运维（hm- 前缀，Hermes 专属）
| 关键词 | 内容 | 文件 |
|--------|------|------|
| hm-identity | Hermes身份 | hm-identity.md |
| hm-model | 模型配置 | hm-model-config.md |
| hm-gateway | 网关运维 | hm-gateway-ops.md |
| hm-terminal | 终端配置 | hm-terminal-config.md |
| hm-wsl-migration | WSL迁移对接修复(4断点:delegation/memtensor/embedding/cron) | hm-wsl-migration-docking-fixes.md |

### 其他
| 关键词 | 内容 | 文件 |
|--------|------|------|
| codegraph-setup | CodeGraph设置 | shared-codegraph-setup.md |
| graphify-setup | graphify知识图谱skill(跨agent) | shared-graphify-setup.md |
| asset-manager | 资产管理 | shared-asset-manager.md |
| output-directory | 输出目录 | shared-output-directory.md |
| search-sources | 搜索手册(11渠道+国内平台+AI模型库) | search-sources-handbook.md |
| wsl-search-migration | WSL迁移后搜索能力恢复记录 | shared-wsl-search-migration.md |
| skill-hub铁律 | 通用资源统一管理+symlink分发，禁止分散维护 | shared-skill-hub-iron-rule.md |
| baidu-netdisk | 百度网盘规则 | cc-baidu-netdisk.md |
| supervisor-zombie | 僵尸清理 | cc-supervisor-zombie-cleaner-rule.md |
| delivery-verify | 交付验证铁律(防假验证,状态码200≠可用) | shared-delivery-verification-discipline.md |
| openclaw-device-auth | OpenClaw无密码局域网(双认证+portproxy) | shared-delivery-verification-discipline.md |
| search-before-build | ⛔先搜再造铁律(创建新功能前必搜现成方案,禁止直接造轮子) | cc-search-before-build-iron-law.md |

| cc-identity | Claude Code(鲁班)身份定义—我是谁/能力边界/工作方式 | cc-identity.md |
| cc-skill-budget | CC专属Skill预算规则—描述精简+上下文压缩防护 | cc-skill-budget-rule.md |
| cx-identity | Codex专属身份定义—我是谁/能力/工作方式 | cx-identity.md |
| cx-skill-budget | Codex专属Skill预算规则—AGENTS.md精简+Skill加载保护 | cx-skill-budget-rule.md |
| cd-skill-align | Codex技能对齐(Win Desktop=WSL CLI同源20-codex;修BOM/GBK/YAML转义/空壳) | cd-skill-align-20260718.md |
| codex-delegation | Codex委派铁律—调用链/影响分析/代码审查直接派Codex | codex-delegation-rules.md |


### 鲁班自动维修胶囊（9123哨兵二号 luban_repair 历史维修记录，2026-07-05 从101同步）
| 文件 |
|------|
| cc-certain-fix-no-ask-iron-law | 铁律—诊断到确定根因只有一个合理修法时不许问直接做 | cc-certain-fix-no-ask-iron-law.md |

## cc-ddtk-v28-server-intel
多多探客V2.8.0授权服务器情报：res.bin解密方法、API端点探测、升级路径分析、签名机制
详情-> memories/cc-ddtk-v28-server-intel.md

## cc-ddtk-v28-decompile-ownership
多多探客 V2.8 反编译方案存档 + I:\simonapp 路径所有权铁律（已移至trash，内容整合到server-intel）

## cc-vision-mcp-six-agents-setup
看截图技能(vision-mcp)在6家agent的MCP配置位置+启用状态，see_screenshot→8898 Unlimited-OCR链路


## cc-session-stop-summary-hook
CC会话结束总结+列会话ID 内嵌于remind.py(防cc-switch覆盖settings.json删独立hook) 不在101

- [Codex MSIX 启动 AppId](cc-switch-codex-launch-appid.md) — !App不是!Codex, FO-005虚假警报
﻿
### 光盾 RPA(codex-lite, 8765)
| 关键词 | 场景 | 文件 |
|--------|------|------|
| step-protocol | [step]协议:脚本打可机读步骤行→桥/API解析steps[]→UI渲染进度 | guangdun-step-protocol.md |
| log-system-task | 日志系统完善任务书(T1-T14,CC做架构/CD做执行) | I:\.codex\codex-lite\日志系统完善任务书.md |
| project-numbering | 光盾项目编号映射(01-04): 01=抖店商机中心采集 02=抖音收藏夹轻版 03=抖音收藏夹重版 04=日志验证测试 | guangdun-project-numbering.md |

## wsl-ai-factory-deploy
WSL2 Ubuntu双轨部署Codex/Claude Code原生环境(Win10用portproxy非mirrored) see wsl-ai-factory-deploy.md

﻿
## cc-wsl-ai-factory-dual-track
Hermes路由双轨改造(codex-lane非provider,SKILL.md/config.yaml双链改,4坑) see cc-wsl-ai-factory-dual-track.md


## shared-search-three-engines-routing
三套网络搜索(Tavily主力/AnySearch垂直+批量+兜底/DuckDuckGo兜底)按query类型路由,不重复搜. 已装WSL CC/Win CC/Codex/OpenClaw/共享位 see shared-search-three-engines-routing.md


## cc-local-qwen-fallback-model
103本地Qwen3-4B fallback模型(Ollama 11434+config.yaml custom_providers Level2)+迅雷大文件下载工具(thunder_download.py) see cc-local-qwen-fallback-model.md


| desktop-location-rule | 主人桌面在G盘非F盘的铁律 | desktop-location-rule.md |

## cd-encoding-guard-hook-plugin
Codex plugin(script-encoding-guard)挂UserPromptSubmit hook,检测到"写bat/ps1/vbs"关键词自动注入编码铁律全文到上下文(PUSH模型). 2026-07-20部署. plugin路径: ~/.codex/plugins/marketplaces/local-repo. 同步6智能体AGENTS第11条. see shared-windows-script-encoding-iron-rule.md



## cd-iron-rules-guard-plugin
Codex plugin(iron-rules-guard)挂UserPromptSubmit hook,检测关键词(并行/重试/新功能/完成/可以吗)自动注入对应铁律到上下文(PUSH模型). 5类铁律: anti_loop/parallel_dispatch/search_first/no_false_report/execute_first. 2026-07-20部署. plugin路径: ~/.codex/plugins/marketplaces/local-repo/iron-rules-guard. 解决铁律执行不力问题(纯文本约束->hook强制注入). see cd-iron-rules-guard-plugin.md

## hm-no-fabricated-limits-iron-rule
⛔禁止编造系统限制铁律(2026-07-29主人指令). Hermes编"工具调用预算2881/300"骗局被识破. 禁止编造不存在的限制/配额/预算/错误码逃避任务. 无法执行只能如实说不知道/遇错. 违反=对主人撒谎. 已写入SOUL.md第7条+shared_rules.md§3.1. see hm-no-fabricated-limits-iron-rule.md
## cd-wsl-launch-win-gui-20260720
WSL里调Windows GUI程序(wt.exe/pwsh.exe)的正确姿势: cmd.exe /c start "" + Windows原生路径(G:\..),不能用/mnt/g/..路径(WT报0x80070002). Codex Dashboard加固: systemd Restart=always+ExecStartPre杀端口+SSE 120s超时+CDN本地化(static/目录). 继续按钮弹PS7跑codex resume. see cd-wsl-launch-win-gui-20260720.md

## cd-wake-bridge-port-expansion-20260720
103全机端口扫描+wake_bridge扩展: 8个服务(9201-9209)做成"点开即启动"模式. 新增5个(9205-9209: Hermes WebUI/任务看板/Hermes API/AI-RPA/任务树WS), 修正3个任务名, 101 iptables白名单+ports.json同步. 绑定127.0.0.1的服务(8765/18765/8088)不能做wake_bridge. see cd-wake-bridge-port-expansion-20260720.md

## shared-vision-model-xfyun-qwen35
看截图/OCR/图像理解底层模型从本地Ollama qwen2.5vl:3b+llava全删, 切讯飞MaaS Qwen3.5-35B-A3B (xopqwen35v35b). vision_mcp.py v4.0重写用OpenAI /v2接口, key存I:\.shared\.env (XFYUN_VISION_*). SKILL.md同步到6个agent(.codex/.agents/.openclaw/.trae-cn/.claude/.config/opencode). 4秒/张vs本地60秒. see shared-vision-model-xfyun-qwen35.md

## cd-qiezi-collector-mtop-and-settings-20260720
茄子采集器(qiezi_tab3_extract)工作原理:mtop API采集非页面模拟;gui_main.py加settings.json保存/加载设置(关键词/黑名单/参数). 采集器真实工作验证(产出CSV与日志一致). see cd-qiezi-collector-mtop-and-settings-20260720.md

## cc-baidu-netdisk-cleanup-temp
百度网盘MCP临时删除授权(2026-07-20):星云采集包清理任务授权fileupload_tool.py加delete_by_fsids/list_dir/download_file工具. 视频必先下载+配对解析包再删. 非永久铁律变更,任务后恢复. venv重建用Python311(F盘312 DLLs残缺). see cc-baidu-netdisk-cleanup-temp.md
## cd-baidu-netdisk-cleanup-project
百度网盘星云采集包清理项目(2026-07-25):独立项目归档在J盘active/20260725_百度网盘星云采集包清理/. 含可复用API库lib/baidu_netdisk_api.py(import即用), 全量清单data/packs_list.json(105910条), 三阶段处理脚本tools/process_trash.py(扫描视频→下载→批量删除). 桌面监控器百度网盘清理监控.bat. 后期网盘新需求直接import API库. see项目README.md

## shared-playwright-mcp-browser.md
Playwright MCP 浏览器控制方案(替代紫鸟). 12 profile+CDP+MCP server. 详情见文件.

## cd-iron-rules-guard-plugin
Codex plugin(iron-rules-guard)挂UserPromptSubmit hook,按关键词自动注入对应铁律(反循环/并行派发/先搜再做/防虚报/执行优先)到上下文(PUSH模型). 2026-07-20部署. 已同步: WSL Codex+Windows Codex Desktop(config.toml字段名修正approval_policy/sandbox_policy)+CC(共享local-repo marketplace,plugin install)+TRaE(.trae/rules/iron-rules-guard.md). OC/Hermes靠SOUL.md文本注入(无plugin机制). codegraph MCP因全局目录太大(10000+文件)watchdog超时,改为按项目手动init. see cd-iron-rules-guard-plugin.md

## cd-clipboard-img-to-path-20260720
Win+Shift+S截图后Ctrl+V粘贴图片路径(非图片本身)到Codex/Claude Code对话框. PowerShell7轮询版(while循环+Clipboard.ContainsImage): 检测图片->存PNG->SetText路径回写剪切板. 轮询版优于消息泵版(Application.Run在WSL interop下不稳定). VBS隐藏启动+HKCU Run开机自启. 防重复用图片宽高签名. see cd-clipboard-img-to-path-20260720.md

## cd-win-codex-port-mismatch
Codex Desktop读F盘.codex/config.toml不读D盘!7/23删F盘model_provider→7/24报401(讯飞key直发api.openai.com). 修复:F盘config.toml必须保留完整model_provider+base_url=15723; auth.json也要在F盘(不能只放D盘). Claude Desktop配15724端口但无进程监听(待查). responses_url(v1/responses)对Claude Code无意义(用Anthropic协议),Codex已配通. see cd-win-codex-port-mismatch.md
| hermes-upgrade | Hermes v0.18.2→v0.19.0升级+terminal/MCP/lo | cd-hermes-v019-upgrade-config-unify.md |

## cd-port-manager-103-blind-spot-20260724
端口管理器(18801)架构缺陷: 只扫101本机(ss -tulnp读/proc/net/tcp), 103(Windows)端口完全不扫. WINDOWS_PORTS是静态死字典(14个写死端口,不含8090/8096). 8090在ports.json注册为"Gemini Proxy"(101本机Docker),和103的Filebrowser混淆. drift检测不覆盖103. AssetManager(NSSM AssetManagerWeb2)多次抢占103:8090挤掉filebrowser proxy.py, 端口管理器毫无感知. 交接文档在J盘 active/20260724_端口管理器103探活盲区/README.md 交鲁班改. see cd-port-manager-103-blind-spot-20260724.md

## cd-skills-manager-nssm-path-fix-20260724
SkillsManager(8096)NSSM配置错误: AppParameters指向不存在的D:\SimonApp\core\资产管理\skills_manager_launcher.py, 正确路径是I:\skill-hub-manager\launcher\skills_manager_launcher.py. AppDirectory也错(GBK乱码璧勪骇绠＄悊). 修复: nssm set AppParameters/AppDirectory/AppStdout/AppStderr, 重启服务. launcher内置看门狗(60秒探活exe,5分钟窗口最多重启3次). exe路径: I:\skill-hub-manager\src-tauri\target\release\skill-hub-manager.exe. see cd-skills-manager-nssm-path-fix-20260724.md
## cd-shared-rules-injection-20260725
Codex配置架构统一: 总规则从I盘shared_rules.md用SessionStart hook注入(替代3个手写插件iron-rules-guard/script-encoding-guard/word-wps), 技能从H盘Skill Hub 00-canonical分发到20-codex(47->48个). 手写插件全删, 改shared-rules-injector插件. F盘.codex/AGENTS.md改软链指向I盘. see cd-shared-rules-injection-20260725.md
- [端口→项目定位真相](cd-port-project-lookup-truth-20260726.md) — 哨兵二号=9123(Sentinel Hub v2, hub_v2.py, cwd:/mnt/court_storage/migrated-from-root/hermes/sentinel-hub-v2). /api/projects返回82项目/72已建codegraph索引(完整,非简易). /api/codegraph返回false是因为哨兵进程自己cwd没.codegraph. 8088=codex-dashboard(server.py,桌面14-脚本与代码). 从端口定位项目正确链路: ss -ltnp→PID→/proc/PID/cwd→项目目录. 我之前误把8765/8766当哨兵本体、误判codegraph是简易型,均是错记忆,以此条为准.

- [鲁班任务A:项目动态扫描器](cc-port-scan-all-projects-20260726.md) — scan_all_projects.py扫描Obsidian归档目录frontmatter+合并_项目元信息.json生成project_inventory.json(226项目),替代9123哨兵写死PROJECTS数组. 配套_项目元信息扩展规范.md定义字段标准. 验证:498md→226项目,path全有,23有端口. 哨兵API验证待墨工重启. 写域:scan_all_projects.py+规范md,不碰project_status_monitor.py(墨工改).
| cd-npm-prefix-unify-e-drive-20260726 | Windows端npm升级codex/claude后版本没变: npm pref | cd-npm-prefix-unify-e-drive-20260726.md |
- [鲁班任务B:补建CodeGraph索引](cc-codegraph-backfill-20260726.md) — /api/projects口径82/82缺失0达成(改inventory字段). batch实时口径41→87. 关键:哨兵双口径(inventory快照字段 vs batch 103实时查db,2h缓存). 三机器拓扑:101跑哨兵+6个SimonApp项目,103跑batch+大部分项目,本机WSL≠103. codegraph.cmd用@start /B异步→必须直接同步调node+codegraph.js传完整路径. 跨机器建索引:scp脚本到101再传103跑python. 剩余139 not_indexed全是inventory脏数据(61已删路径+76单文件误录+2不该建),属墨工project_status_monitor.py治理.

## cd-codegraph-auto-maintain-20260726
CodeGraph自动维护体系: 哨兵101上codegraph-daemon.timer每30分钟跑一遍→SSH到103扫Obsidian归档(91项目)→检查.codegraph索引→缺的自动建→同步codegraph_path到ports.json(端口说明文件)→生成报告. /api/resolve?port=XXX输端口返回项目+codegraph路径. 101用户名simon密码123456. 103 codegraph命令在I:\codegraph\current\bin\codegraph.cmd. see cd-codegraph-auto-maintain-20260726.md

## cd-windows-shutdown-hang-fix-20260728
Windows 103关机/睡眠/重启全卡在"切换登录状态"80-112秒: 根因是AutoEndTasks未设置+6个nssm服务+Tabbit/微信/Trae不响应logoff. 修复: 注册表AutoEndTasks=1/WaitToKillAppTimeout=5000/HungAppTimeout=3000/WaitToKillServiceTimeout=5000. 做了PowerShell+WinForms GUI(SleepManager.ps1)支持定时睡眠(默认03:00)+睡前杀阻止进程+定时唤醒+诊断面板. 桌面放StartSleepManager.bat启动+fix_shutdown_hang.reg导入. see cd-windows-shutdown-hang-fix.md

## ccswitch-user-version-crash (2026-07-29)
- 胶囊: `ccswitch-user-version-crash-20260729.md`
- 关键词: cc-switch, user_version, schema, 打不开, Tauri, 数据库版本过新
- 详情→ shared-gateway-101-watchdog-protection.md

## shared-gateway-101-watchdog-protection (2026-07-29)
- 胶囊: shared-gateway-101-watchdog-protection.md
- 关键词: gateway-101, 看门狗, dongfeng1-adapter-proxy-v3, token-tap, scp覆盖, ECONNREFUSED, 生产链路保护
- 详情→ shared-gateway-101-watchdog-protection.md

## duoduo-anti-detect (2026-07-30)
- 胶囊: duoduo-anti-detect.md
- 关键词: 多多探客, 拼多多, 风控, Playwright, 反检测, 指纹混淆, Canvas, WebGL, MAC克隆, 腾达路由器
- 详情→ memos: 项目路径 /mnt/j/SimonApp/AI-Workspace/20260730_duoduo_anti_detect/
| 20260730_223000 | 端口索引体系+回调铁律+归档技能完善+Obsidian资产补全 | done | 2026-07-30 | shared_rules.md 第九条(端口即项目索引)+第十条(外派回调铁律) + archive-session技能8步完善 + Obsidian 38个新档案 + inventory 123条 + 全6Agent同步 |


## shared-wsl2-localhost-trap (2026-07-31)
- 胶囊: shared-wsl2-localhost-trap.md
- 关键词: WSL2, localhost, 127.0.0.1, base_url, config.toml, 网络陷阱
- 详情→ shared-wsl2-localhost-trap.md
"

## shared-api-channel-protection-iron-rule (2026-07-31)
- 胶囊: shared-api-channel-protection-iron-rule.md
- 关键词: API渠道保护, base_url, config.toml, settings.json, 禁改清单, 19900, 15723, WSL2 localhost陷阱
- 详情→ shared-api-channel-protection-iron-rule.md

## cookie-vault-wake-bridge-integration (2026-07-31)
- 胶囊: cookie-vault-wake-bridge-integration.md
- 关键词: Cookie Vault, 唤醒桥, wake-bridge, 域名分组, 活跃度排序, PORT_GUARD, 计划任务, 按需拉起
- 详情→ cookie-vault-wake-bridge-integration.md

## cd-qiezi-cookie-vault-integration-20260731
茄子采集器(qiezi_tab3_extract)对接Cookie Vault(17530端口).browser_controller.py加CookieVaultClient类,启动时自动从Vault拉淘宝cookie注入Chrome,check_cookie_status()状态检查,refresh_from_vault()手动刷新.gui_main.py加状态栏定时检查+过期弹窗提醒+从Vault刷新按钮. smoke3验证通过(注入成功+采集到item.taobao.com链接). see cd-qiezi-cookie-vault-integration-20260731.md
## cd-qiezi-web-vault-wakebridge-20260731
茄子采集器从桌面GUI改Web服务(Flask 9213)+Cookie Vault对接+唤醒桥9213注册+101端口防火墙ports.json注册. see cd-qiezi-web-vault-wakebridge-20260731.md
| shared-harness-protocol | 统一Harness协议——三平台共用的AI自主工作框架(验收前置+评估闭环+上下文续接) | shared-harness-protocol.md |

## cd-port-keeper-103-20260801
103端口保活模块部署到101哨兵.在agent_function_test.py加daemon线程每10分钟SSH检查103关键端口(netstat),挂了自动执行重启命令.配置在config_v2.yaml的port_keeper.watch_list,后续加服务只改配置不改代码.首批接入4个端口:8090(FileBrowser反代)/8091(FileBrowser后端)/19001(OpenClaw)/8648(Hermes WebUI). see cd-port-keeper-103-20260801.md

## shared-network-download-env (2026-08-01)
- 胶囊: shared-network-download-env.md
- 关键词: 网络, 下载, Clash, 迅雷, WSL, 代理, curl, mihomo, GitHub超时, pypi超时
- 详情→ shared-network-download-env.md

## shared-reverse-pentest-toolkit-20260801 (2026-08-01)
- 胶囊: shared-reverse-pentest-toolkit-20260801.md
- 关键词: 逆向, 渗透, radare2, ghidra, jadx, angr, frida, nmap, sqlmap, gobuster, ffuf, 破甲工具链, CTF技能
- 详情→ shared-reverse-pentest-toolkit-20260801.md

## shared-network-download-env (2026-08-01)
- 胶囊: shared-network-download-env.md
- 关键词: 网络, 下载, Clash代理, 迅雷, WSL隔离, thunder_download.py, pypi超时
- 详情→ shared-network-download-env.md
| 20260801_170000 | E盘清理与迅雷修复 | ✅完成 | memories/shared-e-drive-cleanup-20260801.md | E盘7GB→34GB，迅雷WAL清理，5目录转J盘junction |

| shared-skill-auto-trigger-iron-rule | 技能自动触发铁律——三平台禁止唤醒词,Agent自行扫描技能目录动态匹配 | shared-skill-auto-trigger-iron-rule.md |
| shared-agent-channel | 多Agent共享消息板——SQLite消息板,Agent间双向通信,循环防护max_hops=6 | active/20260801_agent_channel/agent_channel.py |