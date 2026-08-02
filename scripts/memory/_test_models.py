#!/usr/bin/env python3
"""
测试讯飞 API 不同模型名,找出能用的
"""
import json
import subprocess
import time

URL = "http://192.168.0.101:18721/v1/messages"
API_KEY = "aec188e7d7c4a880a0ea74950ef09568:MGU4ZTVlMTg4NWZiMmY2MTE3YTU4NTk0"

CANDIDATE_MODELS = [
    "xopglm52",
    "xopglm51",
    "glm-5.2",
    "glm-5.1",
    "glm52",
    "glm51",
    "GLM-5.2",
    "xop-glm-5.2",
]

PAYLOAD_TEMPLATE = {
    "max_tokens": 50,
    "messages": [{"role": "user", "content": "回复OK"}]
}


def test_model(model):
    payload = PAYLOAD_TEMPLATE.copy()
    payload["model"] = model
    cmd = [
        "curl", "-s", "-w", "\nHTTP %{http_code} %{time_total}s",
        "-X", "POST", URL,
        "-H", "Content-Type: application/json",
        "-H", f"x-api-key: {API_KEY}",
        "-H", "anthropic-version: 2023-06-01",
        "-d", json.dumps(payload),
        "--max-time", "15",
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20,
                          encoding="utf-8", errors="replace")
        return r.stdout
    except subprocess.TimeoutExpired:
        return "TIMEOUT"


print("=" * 60)
print("测试讯飞 API 模型名")
print("=" * 60)

results = []
for model in CANDIDATE_MODELS:
    print(f"\n[{model}] 测试中...")
    out = test_model(model)
    # 判断是否成功
    is_success = "HTTP 200" in out and "AppIdNoAuthError" not in out
    status = "✅" if is_success else "❌"
    # 提取关键信息
    lines = out.strip().split("\n")
    body = "\n".join(lines[:-1]) if lines else ""
    http_line = lines[-1] if lines else ""
    # 截取 body 前 200 字符
    body_short = body[:200]
    print(f"  {status} {http_line}")
    print(f"  body: {body_short}")
    results.append((model, is_success, http_line, body_short))

print("\n" + "=" * 60)
print("汇总:")
print("=" * 60)
success_models = []
for model, ok, http_line, body in results:
    mark = "✅" if ok else "❌"
    print(f"  {mark} {model:20s} {http_line}")
    if ok:
        success_models.append(model)

if success_models:
    print(f"\n🎉 可用模型: {success_models}")
    print(f"   推荐: {success_models[0]}")
else:
    print("\n⚠️ 所有候选模型都不可用,需要检查讯飞 API 配置")

print("=" * 60)
