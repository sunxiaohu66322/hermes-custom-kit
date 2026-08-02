# 语音输入纠错系统 (Voice Input Correction)

## 概述

Hermes plugin，自动检测并纠正语音输入法（闪电说/讯飞）产生的同音/近音错误。3层纠错架构：规则精确匹配 → 拼音/英文模糊匹配 → LLM语义判断。

## 技术架构

```
用户输入 → Layer 1: 精确匹配（<1ms）
              ↓
         Layer 2: 模糊匹配（拼音+Levenshtein，<10ms）
              ↓
         Layer 3: LLM语义判断（讯飞二号，<3s，仅歧义词触发）
              ↓
         纠错后文本 → LLM
```

## 文件清单

| 文件 | 用途 |
|------|------|
| `~/.hermes/plugins/voice-correction/__init__.py` | Plugin入口，注册pre_llm_call hook |
| `~/.hermes/plugins/voice-correction/corrector.py` | 4层纠错引擎 |
| `~/.hermes/plugins/voice-correction/dictionary.py` | 静态词典+学习词典管理 |
| `~/.hermes/plugins/voice-correction/learner.py` | 用户反馈学习模块 |
| `~/.hermes/plugins/voice-correction/llm_judge.py` | Layer 3 LLM语义判断（讯飞二号） |
| `~/.hermes/data/voice_corrections.yaml` | 静态纠错词典 |
| `~/.hermes/data/voice_learning.json` | 学习词典（运行时积累） |

## 统一Key管理

讯飞二号API Key从 `~/.hermes/.env` 读取：
```
XFYUN_API_KEY=xxx
XFYUN_ANTHROPIC_URL=https://maas-coding-api.cn-huabei-1.xf-yun.com/anthropic
```

更新Key只需改 `.env` 文件，所有使用讯飞二号的组件自动生效。

## 配置

config.yaml中已注册：
```yaml
plugins:
  enabled:
    - voice-correction
```

## 依赖

- pypinyin (已安装)
- python-Levenshtein (已安装)
- python-dotenv (已安装)
- requests (已安装)

## 验证命令

```bash
cd /home/simon/.hermes/plugins/voice-correction
python3 -c "
from dictionary import VoiceDictionary
from corrector import VoiceCorrector
d = VoiceDictionary()
c = VoiceCorrector(d)
print(c.correct('打开OpenCloud', ''))  # → OpenClaw
print(c.correct('帮我看一下筛选的状态', 'hermes系统'))  # → session
"
```

## 恢复步骤

1. 确保依赖已安装: `pip install pypinyin python-Levenshtein python-dotenv`
2. 确保 `.env` 中有 `XFYUN_API_KEY`
3. 确保 config.yaml plugins.enabled 包含 `voice-correction`
4. 重启 Hermes gateway

## 创建时间

2026-06-09
