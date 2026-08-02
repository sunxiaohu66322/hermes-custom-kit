#!/usr/bin/env python3
"""测试 xunfei-proxy 的 stream 模式"""
import json
import http.client
import time

URL = "192.168.0.101:18721"
PAYLOAD = {
    "model": "xopglm52",
    "max_tokens": 50,
    "stream": True,
    "messages": [{"role": "user", "content": "回复OK"}]
}

print("=" * 60)
print("测试 xunfei-proxy stream 模式")
print("=" * 60)

conn = http.client.HTTPConnection(URL, timeout=15)
headers = {
    "Content-Type": "application/json",
    "x-api-key": "test",
    "anthropic-version": "2023-06-01",
}
body = json.dumps(PAYLOAD)
print(f"请求: POST /v1/messages stream=True")
start = time.time()
conn.request("POST", "/v1/messages", body=body, headers=headers)
resp = conn.getresponse()
print(f"HTTP {resp.status} (首字节 {round(time.time()-start, 2)}s)")
print(f"Headers: {dict(resp.getheaders())}")

# 读 stream
print("\n=== stream 数据 ===")
chunk_count = 0
total_bytes = 0
while True:
    chunk = resp.read(4096)
    if not chunk:
        break
    chunk_count += 1
    total_bytes += len(chunk)
    text = chunk.decode("utf-8", errors="replace")
    # 只打印前 3 个 chunk 的内容
    if chunk_count <= 5:
        print(f"  [chunk {chunk_count}] {len(chunk)}B: {text[:200]}")
    elapsed = round(time.time() - start, 2)
    if elapsed > 10:
        print(f"  ⚠️ 已超过 10s,停止读取 (共 {chunk_count} chunks, {total_bytes}B)")
        break

duration = round(time.time() - start, 2)
print(f"\n=== 完成: {chunk_count} chunks, {total_bytes}B, {duration}s ===")
if duration < 5:
    print("✅ stream 正常关闭")
else:
    print("⚠️ stream 可能没有正常关闭")
conn.close()
