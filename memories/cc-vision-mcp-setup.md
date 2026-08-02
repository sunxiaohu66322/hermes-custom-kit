---
name: cc-vision-mcp-setup
description: 本地视觉技能架构 — 纯Ollama qwen2.5vl:3b一个模型同时做OCR+图像理解,看截图技能简化版
metadata:
  type: project
decayType: decision
---

本地图片识别技能架构(2026-07-18 重构: 清掉讯飞API+llama,纯Ollama单模型版)。

**核心决策(2026-07-18主人定)**: 之前的多层降级链(讯飞→llama→Ollama→RapidOCR)太复杂。主人澄清"llama"是"ollama"的语音输入错误,从没下过llama-server。改用 **qwen2.5vl:3b 一个模型**同时做OCR和图像理解,简化看截图技能不再自动分配。

## 技能架构

**三个 skill**(软链源 /mnt/h/skill-hub/00-canonical,分发到9个Agent):
- `see-screenshot` — 统一入口,hint决定任务
- `ocr-image` — 底层纯文字提取
- `analyze-image` — 底层图像理解
- `ditto-screenshot` — 从Ditto剪贴板取图

**MCP server**: `F:\vision-models\vision_mcp.py`(v3.0.0 纯Ollama版,纯标准库,stdio NDJSON)
- `call_ollama_vision(b64, prompt, for_ocr)` — 主力,调 `http://127.0.0.1:11434/api/generate`,model=qwen2.5vl:3b,payload=`{model,prompt,images:[b64],stream:false,options:{temperature,num_ctx:4096}}`。for_ocr=True时temperature=0。
- `ocr_image` — qwen2.5vl:3b主 → RapidOCR/CPU兜底(Ollama挂时)
- `analyze_image` — qwen2.5vl:3b(图像理解,无CPU兜底)
- `see_screenshot` — 简化:hint含"描述/分析/理解/是什么/有什么/describe"→图像理解,否则OCR。不再自动判文字密度。

**config.json**: `F:\vision-models\config.json` 只有 `ollama` 段 `{host,model:qwen2.5vl:3b,timeout_sec:180,enabled:true}`。改模型只动此文件。

**日志**: `F:\vision-models\logs\vision_mcp.log`(logging文件+stderr)。

**venv**: `F:\vision-models\venv\`(Python311, 装rapidocr_onnxruntime)。vision_mcp.py本身纯标准库不依赖venv,但RapidOCR懒加载需venv。

## qwen2.5vl:3b 验证(2026-07-18)
- OCR: 识别登录页截图"手机登录/邮箱登录/手机号码/验证码/发送验证码/登录/收不到验证码/其他登录方式/头条",准确。比讯飞还多识别出TikTok/抖音。
- 图像理解: 描述"蓝色登录按钮""发送验证码按钮""收不到验证码链接""TikTok和头条图标""多种登录方式",568字完整布局分析。
- **一个模型两个任务都行**,就是主人要的"既能OCR又能图片理解"。
- minicpm-v:ocr/latest 实测输出"888..."垃圾(模型坏),已删。

## Skill Hub 分发(9个Agent)
看截图技能已分发到9个Code Agent,vision-mcp注册位置:
- Claude Code鲁班: `/mnt/i/.claude/mcp.json` + `/mnt/f/Users/Administrator/.claude.json`
- Codex墨工(Win): `/mnt/d/Users/Administrator/.codex/config.toml`(TOML `[mcp_servers.vision-mcp]`)
- OpenClaw: `.openclaw/openclaw.json`
- Trae Code: `.trae-cn/mcp_config.json`
- Hermes: `/home/simon/.hermes/config.yaml`
- OpenCode: `.config/opencode/opencode.json` (mcp.<name> schema)
- ZCode: `.zcode/v2/config.json`(预防性,ZCode未装)
- WSL Claude: `/home/simon/.claude/mcp.json`
- WSL Codex: `/home/simon/.codex/config.toml`

canonical源3个SKILL.md(see/ocr/analyze)是纯Ollama版,已同步44+36个SKILL.md到各Agent(按编码:Hermes=utf-8-sig BOM,其余=utf-8)。

## WSL侧vision-mcp关键方案
- WSL的Code Agent(Claude/Codex)的vision-mcp command=`/mnt/f/vision-models/venv/Scripts/python.exe`(WSL路径),args=`F:\vision-models\vision_mcp.py`(**Windows路径**,Windows python不认/mnt/f POSIX路径)。
- 这样vision_mcp作Windows进程跑,11434/Ollama/RapidOCR全可用。不需WSL单独装。
- WSL2 NAT限制: WSL python3探不到Windows的127.0.0.1:11434(llama/ollama绑Windows回环,WSL2 NAT隔离)。所以WSL侧必须用Windows python.exe跑。

## 看截图速度优化(2026-07-18)
主人反馈看截图慢(5分钟)。根因+修复:
1. **OLLAMA_KEEP_ALIVE 调长**: 原值2m(模型2分钟不用就卸载,下次又要60s加载)。改为30m(用户环境变量已设),模型常驻显存30分钟。`[Environment]::SetEnvironmentVariable('OLLAMA_KEEP_ALIVE','30m','User')` + 重启ollama让生效。qwen2.5vl:3b占显存2G,常驻后热调用0.4s(冷启动27.7s)。
2. **Code Agent直接调工具,别写脚本**: vision-mcp已注册到各Agent的mcp.json,看到"看截图"应直接调`see_screenshot` MCP工具,不要手工编排(Ditto取图→转png→写python→powershell调那一套是调试用的,不是正道)。MCP server在Claude Code启动时连接,新会话自动加载vision-mcp工具。
3. **WSL会话工具可用性**: vision-mcp注册在`/home/simon/.claude/mcp.json`,但只在会话启动时加载。若当前会话启动时mcp.json没该配置(或会话已运行),工具不可用,得重启会话。

## Ollama服务
- ollama.exe: `D:\Users\Administrator\AppData\Local\Programs\Ollama\ollama.exe`
- 模型目录: `I:\ollama-models`(`OLLAMA_MODELS=I:\ollama-models` 用户环境变量已设)
- 启动: `ollama serve`(需环境变量OLLAMA_MODELS=I盘生效)。Start-Process启动时要用`$env:OLLAMA_MODELS='I:\ollama-models'; Start-Process ollama.exe -ArgumentList 'serve'`让进程继承。
- 剩余模型: qwen2.5vl:3b(主力,2.98GB) + shaw/dmeta-embedding-zh(embedding,0.38GB,非视觉)。已删minicpm-v:ocr/latest、llava:7b/7b-v1.6。
- 删模型API: `DELETE http://127.0.0.1:11434/api/delete` body `{"name":"model"}`(不是POST,POST返405;CLI ollama rm 若OLLAMA_MODELS没传给CLI进程会报"something went wrong")。

## Ditto剪贴板取图
- 正在用的库: `F:\Users\Administrator\AppData\Roaming\Ditto\Ditto.db`(F盘!不是C/D盘停更旧库)
- Main表存文本/元数据,图片BLOB在Data表(列:lID,lParentID,strClipBoardFormat,ooData)。格式名`CF_DIB`,BLOB是BITMAPINFOHEADER(无文件头),提取时手动拼BM+40字节头+payload。
- 最新图片=`SELECT Data.* FROM Data JOIN Main ON Data.lParentID=Main.lID WHERE strClipBoardFormat='CF_DIB' ORDER BY Main.lDate DESC`。WSL能直接读SQLite。

## WSL互操作(2026-07-17修)
- 症状: WSL调任何.exe报Exec format error;powershell命令名not found。
- 根因: wsl.conf `appendWindowsPath=false` + binfmt WSLInterop未注册。
- 修复: `sudo bash -c 'echo ":WSLInterop:M::MZ::/init:PF" > /proc/sys/fs/binfmt_misc/register'`(临时);wsl.conf改`appendWindowsPath=true`(永久,需wsl --shutdown重启)。
- 修后: WSL能Popen Windows python.exe/cmd/powershell,能调ollama/llama-server等。WSL侧调Windows能力从此可用。

## 已废弃(勿回退)
- ❌ 讯飞OCR API(se75ocrbm): 2026-07-18主人要求清掉,config.json和vision_mcp.py已删全部讯飞代码。
- ❌ llama-server/unlimited-ocr GGUF: "llama"是ollama误听,从没下过。F:\vision-models\llama-cpp-bin(1.2G)+unlimited-ocr-gguf(2.9G)+qwen2vl-2b(4.2G)已删。
- ❌ ollama qwen2.5vl:3b 之外的视觉模型(minicpm-v/llava): 已删,实测坏的或未用。
- ❌ vision_api*.py / florence2 / start_llama_server.bat: 旧版残留,已删。
- ❌ 8899端口vision_api / 11434 ollama minicpm-v: 旧文档写过,实际已废弃。

[[shared-asset-manager]]
