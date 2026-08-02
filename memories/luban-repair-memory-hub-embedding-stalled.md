---
decayType: derived
---
# 维修胶囊: memory-hub embedding 停摆 — ollama server 起不来

- 日期: 2026-07-22
- 节点: 103 (ollama) → 101 (memory-hub)
- 服务: memory-hub (101:8791) + ollama (103:11434)
- 端口: 8791 (hub), 11434 (ollama)

## 故障现象
- hub 服务存活，HTTP 200，health 报 `embedding: true`
- 但 `embedded` 计数停在 204402 不动（1万+条没向量化）
- `writer_stats.embedded: 0`

## 根因
ollama GUI 壳子 (`ollama app.exe`) 启动时读私钥 `F:\.ollama\id_ed25519` 失败:
`The path cannot be traversed because it contains an untrusted mount point`
→ server 进程启动超时 → 11434 端口不开 → embedding worker 静默空转

## 诊断命令
```bash
# 1. 查 embedded 是否增长（停了 = embedding worker 空转）
curl -s http://192.168.0.101:8791/api/stats | python3 -c "import sys,json; d=json.load(sys.stdin); print('embedded:', d['embedded'], '/', d['total_turns'])"

# 2. 测 ollama 端点（Connection refused = server 没起来）
curl -s --max-time 5 http://192.168.0.103:11434/api/tags

# 3. 查 ollama app 日志（找 "not ready" 和 "untrusted mount"）
cat /mnt/f/Users/Administrator/AppData/Local/Ollama/app.log | grep -E "not ready|untrusted"

# 4. 查 ollama 端口（只有 20962 = GUI壳子，没 11434 = server没起）
netstat -an | findstr 11434
```

## 修复
```bash
# 杀掉 GUI 壳子
taskkill /IM "ollama app.exe" /F

# 用 CLI 启动 server（绕过私钥问题）
# OllamaServer.bat:
# @echo off
# set OLLAMA_HOST=0.0.0.0:11434
# set OLLAMA_MODELS=I:\ollama-models
# set HTTP_PROXY=
# set HTTPS_PROXY=
# "F:\Users\Administrator\AppData\Local\Programs\Ollama\ollama.exe" serve

# 创建开机自启计划任务
schtasks /create /tn OllamaServer /tr "F:\Users\Administrator\Desktop\OllamaServer.bat" /sc onstart /ru Administrator /rl highest /f
```

## 验证
```bash
curl -s http://192.168.0.103:11434/api/tags  # 应返回模型列表
curl -s http://192.168.0.101:8791/api/stats  # embedded 计数应增长
```

## 教训
- `embedding: true` 在 health 端点只是 `bool(EMB_ENDPOINT)` 配置标志，不代表 ollama 真能连
- ollama GUI 壳子 (ollama app.exe) 和 server (ollama.exe) 是两个进程
- F 盘 untrusted mount 会导致读 `F:\.ollama\id_ed25519` 失败
- 已修 hub_api.py: health 新增 `embed_alive` 字段(120秒内有成功才算 alive)
