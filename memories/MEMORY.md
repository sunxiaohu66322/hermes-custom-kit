---
decayType: invariant
---
http_proxy陷阱: env http_proxy=127.0.0.1:7890存在。PUT/DELETE返502。解法:POST+_method:'PUT'。
§
网络与下载环境(铁律·每次会话生效):
  Clash代理: Windows端127.0.0.1:7890(mihomo,只绑127.0.0.1,WSL无法直连)
  WSL下载: 用curl.exe -x http://127.0.0.1:7890 -L -o G:\tmp\... <URL>
  大文件下载: 迅雷! python3 /mnt/i/.hermes/scripts/thunder_download.py <URL>
  迅雷下载目录: D:\AV\ (WSL: /mnt/d/AV/)
  GitHub直连: WSL超时,必须走Windows代理或迅雷
  pip下载: pypi.org WSL直连超时,需Windows curl.exe下载wheel再pip install
§
工作规则: 一口气做完不问确认。配置修复直接动手做完汇报。要结果不要分析。被纠正直接查证不辩解。修东西追根因一次到位。发现问题直接修不问"要不要修"。
§
主人偏好: 要结果不要分析。中文沟通。称用户为主人。直接修不问。
§
放权深度铁律(2026-07-14): 主上说"做好方案直接实施不需要给我看"时,执行模式=先建任务日志→摸清现状→写方案→连续执行→做完一次性汇报。禁止中途停下来问"要不要继续"。但禁止盲目动手装系统级软件前不探查现状。
§
Hermes禁编程(07-15): 禁止自己做编程活,必须派鲁班/墨工,只做路由/汇总/决策。
§
J盘(07-22): AI专属盘,启动后cd /mnt/j/SimonApp/AI-Workspace/。
§
Gantt看板(07-30): J盘gantt_dashboard/。后端9130读state.db+dashboard.db。前端9131(v2 div)、9132(v1 SVG)。用户更认可v1"比例准确"。核心:真甘特图(时间刻度+时长)、不要主控绿条、对话名用WebUI标题、勾选用useRef防覆盖、Agent编号(鲁班1号)、监控智能路由。WSL2保活:crontab+portproxy刷新+101远程监控。
§
Cookie Vault(08-02):http://172.30.192.1:17530/scan-domain?domain=X获取cookie注入Chrome。CDP attach不继承cookie→用add_cookies()。禁止说"阻塞"让主人手动登录。
§
模型:101 GLM-5.2(15722,Anthropic Messages)。视觉(08-02修):auxiliary.vision走101代理+api_mode=anthropic_messages+xopqwen35v35b。101代理dongfeng1已改:视觉模型不强制改xopglm52。config.yaml YAML语法错误会导致全配置被忽略。
§
调查纪律(07-30): 系统调查必先回看MemOS+Obsidian+历史会话,不许凭印象。主人连续纠正3次:"你确定没调查错?"不能只看表面就断言没配置。
§
唤醒桥新端口(07-30): 101注册新端口后需加iptables PORT_GUARD规则(tcp+udp)+持久化。新技能:gui-to-web-conversion(PySide6转http.server单文件Web)。
§
哨兵v4(07-31): 9123+8097+daemon v4。I:\.hermes是JUNCTION(SSH不可穿透),codegraph.cmd异步→直接调node.exe。技能:sentinel-hub-v2-operations。
§
OSS+8088(08-01): 6Skill装3agent。8088白屏=portproxy过期→netsh。
§
Harness+Pool(08-02): Agent Channel 9216看板,鲁班进程池8槽。claude --bg不兼容GLM→用9216看板替代。
§
模型选型(08-02): 执行类(coder_worker/tester)→xopdeepseekv4flash；推理类(developer_main/secondary/lead_agent)→xopglm52。主人纠正："主开发模型你还换？" 不用执行模型替换强推理角色。
§
XMind(08-01): 操作content.json。app.asar逆向225样式类。画廊API:xmind.app/_api/share/maps。设计稿9215(5Tab)。
§
Tabbit CDP(08-02): 端口9222只绑Win侧。WSL用powershell.exe桥接，$_被bash吞→用.ps1+File。提示词妙招不能写跨页面DOM操作。