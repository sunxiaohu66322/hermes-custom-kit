---
name: cc-local-qwen-fallback-model
description: 103本地Qwen3-4B fallback+讯飞一号统一路由(废弃dongfeng2)+迅雷下载
created: 2026-07-19
updated: 2026-07-19
status: active
source: codex
tags: [ollama, qwen3, fallback, xfyun1, thunder, ai-factory]
decayType: decision
---

## [local-qwen-fallback] 本地千问3-4B兜底模型

触发: 智谱4.7 Flash(xopglm52)故障时本地兜底

判断: RTX2060 6GB跑4B Q4量化可行;custom profile支持Ollama OpenAI端点

行动:
- local-qwen3-4b(Q4_K_M,2.5GB),Ollama监听0.0.0.0:11434,已注册Run项自启
- config.yaml fallback_providers加local-qwen3-4b为Level2
- API http://192.168.0.103:11434/v1,context_length设262144(需>64000否则被min_ctx跳过)

避坑: 禁think=false致content空;memory extraction须num_predict≥4096+few-shot;WSL用192.168.0.103非127.0.0.1

详情→: docs/local-qwen-fallback-model.md

## [xfyun1-unified-routing] 讯飞一号统一路由(废弃dongfeng2)

触发: 清理第三方聚合API(othersapi/dongfeng2),所有模型走讯飞MaaS

判断: 讯飞一号MaaS支持多底座;xop前缀+模型名;/v2端点OpenAI格式,/anthropic端点Claude格式

行动:
- 实例:讯飞1#xopglm52(/anthropic,智谱4.7),讯飞1#xopdeepseekv4flash(/v2,DeepSeek-V4)
- 所有auxiliary子模块走讯飞一号:主推理/压缩/编码用xopglm52,curator/web_extract/session_search用xopdeepseekv4flash
- model_lock 6个锁定模型全改xopglm52+讯飞1
- .env清理DONGFENG2_*,保留XFYUN1_*

避坑: xopdeepseekv4flash无横杠(带横杠404);step/kimi/qwen/minimax讯飞不支持500;xopglm51可用;xopdeepseekv4pro可用

详情→: config.yaml(hermes-agent)

## [thunder-large-download] 迅雷大文件下载工具

触发: 下载几个G的模型/数据集,curl/wget慢且易断

判断: 迅雷11多线程加速+断点续传;Thunder.exe接受URL启动GUI

行动:
- 脚本thunder_download.py,调用python thunder_download.py <URL> [--name 文件名]
- subprocess.Popen启动Thunder.exe传URL,GUI接管下载
- 双环境:Win Python直接调;WSL Python用cmd.exe /c start转调

避坑: 迅雷11移除COM接口无法脚本化文件名/路径需GUI确认;ModelScope的/repo路径会命名为repo需mv改名

详情→: thunder_download.py
