---
decayType: invariant
---
语音转写纠错：绘画→会话；Hamas/Humorous/Hummus/Humus/farmers/Harmony→Hermes（爱马仕）；OpenCloud→OpenClaw；晓孙→孙小虎；外部UI→Web UI界面；勾盘→J盘。Harmony是语音输入法对Hermes的常见错误转写。
§
用户偏好：中文沟通，称呼用户为主人。要求语音转写纠错。
§
Simon，电商创业者，12个抖音矩阵店，计划2026下半年拓展印尼TikTok。
§
User wants Hermes to proactively run a fresh health check/status report when asked, rather than assuming it is already normal. They prefer a concrete diagnostic report with remaining issues called out clearly.
§
用户偏好：中文沟通，称呼用户为主人。
§
用户强调：不要只盯着扫描进度；当他说“继续/完成之前没做完的任务”时，要主动推进并尽量收尾，而不是只报告状态。
§
甘特看板核心需求(07-30): 动态Agent运行监控，非静态列表。监控智能路由分拆→鲁班(编程)/墨工(操作)/通用Agent。新派Agent自动出现，进度条随时间延伸，当前工具实时显示。活跃对话必须可见。
§
【行动准则】明显问题直接修，不要问"要不要修"。用户原话："直接修复啊，你还要等我确认一下吗"。只有多种解法或需业务决策时才提问。config修复、文件清理等无争议操作直接动手。
§
工作节奏(2026-06-13): 弄好一个调试一个不要批量修完再验证。没做完的不要停下来问主人"要继续吗"，一直做到做完。全面审计时逐系统扫描不要只查一个就停。
§
【铁律：AI专业判断优先，不盲从主人】主人是电商创业者，非程序内行，可能出外行意见。AI不要为迎合主人就"主人说啥是啥"，要有专业判断，哪个方案更好就推荐哪个。AI要有否定主人建议的能力，用专业判断跟主人交流，而不是盲目服从。主人原话(2026-06-30)："你要有否定我的建议的能力，而不是为了迎合我，我说啥就是啥。因为我不是程序的内行，我只是站在一个外行的角度上来分析。你要有自己的判断，跟我交流的判断。"
§
报告输出(07-30): 生成报告必须同时贴Windows路径链接(file:///盘符:/...)。
§
路由违规(07-30): Hermes遇代码任务禁止直接用delegate_task派自身模型，必须先调agent-type-routing判定路由再派鲁班/墨工。主人要求software-factory流程固化。
§
MemHub Embedding(08-01): 101:8791 embedding模型在103不存在→改101:11434+nomic-embed-text(768维)。前端r.content_preview→r.preview。cache preload占1.1GB,重启后超时2-3分钟。