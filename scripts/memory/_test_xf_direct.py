#!/usr/bin/env python3
"""
直连讯飞官方 API 测试两个 key,绕过 xunfei-proxy
"""
import json
import subprocess
import time

# 讯飞官方 API 直连
XF_HOST = "maas-coding-api.cn-huabei-1.xf-yun.com"
XF_PATH = "/anthropic/v1/messages"

# 两个候选 key
KEY_A = "aec188e7d7c4a880a0ea74950ef09568:MGU4ZTVlMTg4NWZiMmY2MTE3YTU4NTk0"  # settings.json 的
KEY_B = "fd884f41a50c5b5554a883479c395aba:MWY2Mzk1MGNkMThhOTRhZjRmMTBkNDBi"  # xunfei-proxy 的

# 候选模型
MODELS = ["xopglm52", "xopglm51", "astron-code-latest"]


def test_key_model(key, key_label, model):
    """直连讯飞官方 API 测试"""
    payload = json.dumps({
        "model": model,
        "max_tokens": 50,
        "messages": [{"role": "user", "content": "回复OK"}]
    })
    cmd = [
        "curl", "-s", "-w", "\nHTTP_CODE:%{http_code} TIME:%{time_total}s",
        "-X", "POST", f"https://{XF_HOST}{XF_PATH}",
        "-H", "Content-Type: application/json",
        "-H", f"x-api-key: {key}",
        "-H", "anthropic-version: 2023-06-01",
        "-d", payload,
        "--max-time", "15",
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20,
                          encoding="utf-8", errors="replace")
        out = r.stdout
        # 解析结果
        is_ok = "HTTP_CODE:200" in out
        # 截取 body
        lines = out.strip().split("\n")
        http_line = lines[-1] if lines else ""
        body = "\n".join(lines[:-1]) if lines else ""
        return is_ok, http_line, body[:300]
    except subprocess.TimeoutExpired:
        return False, "TIMEOUT", ""


print("=" * 70)
print("直连讯飞官方 API 测试 (绕过 xunfei-proxy)")
print(f"  HOST: {XF_HOST}")
print(f"  PATH: {XF_PATH}")
print("=" * 70)

results = []
for key, key_label in [(KEY_A, "KEY_A(settings.json)"), (KEY_B, "KEY_B(xunfei-proxy)")]:
    print(f"\n--- {key_label} ---")
    print(f"    key: {key[:20]}...")
    for model in MODELS:
        print(f"\n  [{key_label} + {model}]")
        ok, http_line, body = test_key_model(key, key_label, model)
        mark = "✅" if ok else "❌"
        print(f"    {mark} {http_line}")
        print(f"    body: {body}")
        results.append((key_label, model, ok, http_line, body))

print("\n" + "=" * 70)
print("汇总:")
print("=" * 70)
for key_label, model, ok, http_line, body in results:
    mark = "✅" if ok else "❌"
    print(f"  {mark} {key_label:30s} + {model:25s} {http_line}")

success = [r for r in results if r[2]]
if success:
    print(f"\n🎉 可用组合: {[(r[0], r[1]) for r in success]}")
else:
    print("\n⚠️ 所有组合都不可用!")
    print("   可能原因: 讯飞 API Key 过期/欠费/授权变更")
    print("   需要主人去讯飞 MaaS 后台检查")
print("=" * 70)
