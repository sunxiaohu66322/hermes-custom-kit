---
decayType: invariant
---
# 视觉模型: 讯飞 Qwen3.5-35B-A3B 替代本地 Ollama

**日期**: 2026-07-20
**写入者**: 墨工(Codex/CD)

## 背景

原看截图系统用本地 Ollama qwen2.5vl:3b + llava:7b,首次加载60秒,后续5-15秒/张,占GPU且响应慢。

## 变更

- **vision_mcp.py** (F:\vision-models\vision_mcp.py) 底层从 Ollama 切到讯飞 MaaS API
- 模型: `xopqwen35v35b` (Qwen3.5-35B-A3B, 多模态)
- API 端点: `https://maas-coding-api.cn-huabei-1.xf-yun.com/v2` (OpenAI风格, Bearer鉴权)
- 鉴权: `Authorization: Bearer <KEY全串>`,KEY格式 `APPID:APISecret`
- Key 存: `I:\.shared\.env` 的 `XFYUN_VISION_*` 变量
- **删除本地 Ollama 看图模型**: llava:7b-v1.6, qwen2.5vl:3b (通过 DELETE /api/delete 接口)
- **无兜底**: 彻底云端化,不再依赖 RapidOCR/Ollama

## 验证

- Ditto 截图 OCR: 3.8-4.5秒,准确识别中英文+emoji+链接
- 图像理解: 10-12秒,能描述窗口布局/物体/场景
- 支持格式: png/jpg/jpeg/webp/bmp (base64 data URI)

## 同步范围

6个agent的 see-screenshot/ocr-image/analyze-image SKILL.md 全部更新:
.codex / .agents / .openclaw / .trae-cn / .config/opencode / .claude

## 关键文件

- vision_mcp.py: F:\vision-models\vision_mcp.py (v4.0.0)
- config.json: F:\vision-models\config.json
- env: I:\.shared\.env (XFYUN_VISION_* 段)
- skill模板: /tmp/see-screenshot-SKILL.md, ocr-image-SKILL.md, analyze-image-SKILL.md (已清理)

## 避坑

1. 讯飞 MaaS 的 OpenAI 端点是 `/v2` 不是 `/v1`,Anthropic 端点是 `/anthropic/v1/messages`
2. 鉴权用 KEY 全串(APPID:APISecret)做 Bearer token,不需要 HMAC 签名
3. Ollama 0.6.6 的 ollama.exe 在 WSL 直接调用会报错(GPU watchdog timeout),删模型用 DELETE /api/delete API
4. Ollama 模型目录在 C:\Users\Administrator\.ollama\models (manifests + blobs)
5. ollama.exe 实际路径: F:\Users\Administrator\AppData\Local\Programs\Ollama\ollama.exe

## 本地压缩模型 (2026-07-20 补充)

看图切云端后,主人要求压缩也改本地(线上压缩次数烧光)。

### 配置
- 模型: Ollama `qwen2.5:3b` (Q4_K_M, 1.93GB, 32K上下文)
- 用途: OpenClaw helper 副脑 — 对话压缩/技能库/审批/标题/搜索/备忘清理等杂活
- 配置文件: `G:\Users\Administrator\.openclaw\openclaw.json`
  - 新增 provider `ollama-local` (baseUrl=http://127.0.0.1:11434)
  - helper agent model 从 `zhipu-flash/glm-4.7-flash` → `ollama-local/qwen2.5:3b`
- 备份: `.openclaw/_backups/openclaw.json.bak_20260720_vision`

### 避坑
- Ollama 进程的 HTTP_PROXY=7890 是错的(101的端口),导致 ollama pull 卡住
- WSL 里连不上 Windows 的 127.0.0.1:11434 (localhost隔离),测试用 Windows python.exe
- HuggingFace 直连超时(被墙),hf-mirror.com 也慢;ollama pull 最终走 Ollama CDN 成功
- 代理 7897/7890 在 WSL 里都连不上(只监听 Windows 127.0.0.1)
- Windows python.exe 在 WSL 里调用路径要用 Windows 格式(C:\..),不能用 /mnt/c/..
