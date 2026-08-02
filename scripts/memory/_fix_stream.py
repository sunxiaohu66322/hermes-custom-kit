#!/usr/bin/env python3
"""
修复 xunfei-proxy 的 stream 模式
方案: 收到 stream 请求时,转成非 stream 请求发给讯飞,再把响应转成 SSE 格式返回
"""
import shutil
import subprocess
import time
import json
from pathlib import Path

PROXY_PATH = Path("/home/simon/.claude/xunfei-proxy.py")
PROXY_BACKUP = Path("/home/simon/.claude/xunfei-proxy.py.bak.stream-fix")


def step1_backup():
    if PROXY_BACKUP.exists():
        print(f"[1] 备份已存在")
        return
    shutil.copy2(PROXY_PATH, PROXY_BACKUP)
    print(f"[1] 已备份 -> {PROXY_BACKUP}")


def step2_read_current():
    """读取当前 xunfei-proxy.py"""
    text = PROXY_PATH.read_text(encoding="utf-8")
    print(f"[2] 当前文件 {len(text)} 字节")
    return text


def step3_write_fixed():
    """写入修复版 xunfei-proxy.py"""
    new_code = '''import http.server, http.client, urllib.error, json, os, sys, datetime, socket, ssl, time

API_KEY = os.environ.get('XFYUN1_API_KEY', 'aec188e7d7c4a880a0ea74950ef09568:MGU4ZTVlMTg4NWZiMmY2MTE3YTU4NTk0')
BASE_HOST = 'maas-coding-api.cn-huabei-1.xf-yun.com'
BASE_PATH = '/anthropic'
PORT = 18721

def strip_images(data):
    if not data or 'messages' not in data:
        return data, 0
    stripped = 0
    for msg in data['messages']:
        if not isinstance(msg.get('content'), list):
            continue
        filtered = []
        for block in msg['content']:
            if block.get('type') in ('image', 'image_url'):
                stripped += 1
                continue
            filtered.append(block)
        if not filtered:
            filtered = [{'type': 'text', 'text': '[image removed]'}]
        msg['content'] = filtered
    return data, stripped

def log_error(msg):
    ts = datetime.datetime.now().isoformat()
    print(f'[{ts}] ERROR: {msg}', flush=True)

def log_info(msg):
    ts = datetime.datetime.now().isoformat()
    print(f'[{ts}] INFO: {msg}', flush=True)

def convert_to_sse_events(resp_data):
    """把非 stream 响应转成 SSE 事件流格式(anthropic 兼容)
    关键: tool_use block 必须发 input_json_delta,否则 claude CLI 收到空 input
    """
    events = []
    # message_start
    msg_obj = {
        "id": resp_data.get("id", ""),
        "type": "message",
        "role": "assistant",
        "model": resp_data.get("model", ""),
        "content": resp_data.get("content", []),
        "stop_reason": resp_data.get("stop_reason"),
        "stop_sequence": resp_data.get("stop_sequence"),
        "usage": resp_data.get("usage", {}),
    }
    events.append(("message_start", {"type": "message_start", "message": msg_obj}))
    # content_block_start + delta + stop (每个 content block)
    for idx, block in enumerate(resp_data.get("content", [])):
        block_type = block.get("type", "text")
        if block_type == "tool_use":
            # tool_use: start(input空) + delta(input_json_delta完整JSON) + stop
            empty_block = {"type": "tool_use", "id": block.get("id", ""), "name": block.get("name", ""), "input": {}}
            events.append(("content_block_start", {"type": "content_block_start", "index": idx, "content_block": empty_block}))
            input_json = json.dumps(block.get("input", {}), ensure_ascii=False)
            events.append(("content_block_delta", {"type": "content_block_delta", "index": idx, "delta": {"type": "input_json_delta", "partial_json": input_json}}))
            events.append(("content_block_stop", {"type": "content_block_stop", "index": idx}))
        elif block_type == "text":
            events.append(("content_block_start", {"type": "content_block_start", "index": idx, "content_block": block}))
            if block.get("text"):
                events.append(("content_block_delta", {"type": "content_block_delta", "index": idx, "delta": {"type": "text_delta", "text": block["text"]}}))
            events.append(("content_block_stop", {"type": "content_block_stop", "index": idx}))
        else:
            events.append(("content_block_start", {"type": "content_block_start", "index": idx, "content_block": block}))
            events.append(("content_block_stop", {"type": "content_block_stop", "index": idx}))
    # message_delta + message_stop
    events.append(("message_delta", {"type": "message_delta", "delta": {"stop_reason": resp_data.get("stop_reason", "end_turn"), "stop_sequence": resp_data.get("stop_sequence")}, "usage": resp_data.get("usage", {})}))
    events.append(("message_stop", {"type": "message_stop"}))
    return events

class H(http.server.BaseHTTPRequestHandler):
    def _p(self):
        cl = self.headers.get('Content-Length', 0)
        body = self.rfile.read(int(cl))
        processed = body
        is_stream = False
        try:
            parsed = json.loads(body)
            is_stream = parsed.get('stream', False)
            parsed, count = strip_images(parsed)
            if count > 0:
                ts = datetime.datetime.now().isoformat()
                print('[{}] Stripped {} image block(s)'.format(ts, count), flush=True)
            # 关键修复: 强制转成非 stream 请求发给讯飞 API(讯飞 stream 模式有问题)
            parsed['stream'] = False
            processed = json.dumps(parsed).encode()
        except:
            pass
        fwd_headers = {}
        for k, v in self.headers.items():
            kl = k.lower()
            if kl not in ('host', 'authorization', 'content-length', 'transfer-encoding'):
                fwd_headers[k] = v
        fwd_headers['x-api-key'] = API_KEY
        fwd_headers['content-length'] = str(len(processed))

        max_retries = 3
        last_error = None

        for attempt in range(max_retries):
            try:
                ctx = ssl.create_default_context()
                conn = http.client.HTTPSConnection(BASE_HOST, timeout=3600, context=ctx)
                conn.request(self.command, BASE_PATH + self.path, body=processed, headers=fwd_headers)
                if conn.sock:
                    conn.sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
                    if hasattr(socket, 'TCP_KEEPIDLE'):
                        conn.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPIDLE, 60)
                    if hasattr(socket, 'TCP_KEEPINTVL'):
                        conn.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPINTVL, 10)
                    if hasattr(socket, 'TCP_KEEPCNT'):
                        conn.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPCNT, 3)

                resp = conn.getresponse()
                resp_body = resp.read()

                if is_stream:
                    # 客户端要求 stream,但我们用非 stream 请求了讯飞
                    # 现在把完整响应转成 SSE 格式返回
                    try:
                        resp_data = json.loads(resp_body)
                        sse_events = convert_to_sse_events(resp_data)
                        self.send_response(200)
                        self.send_header('Content-Type', 'text/event-stream')
                        self.send_header('Cache-Control', 'no-cache')
                        self.send_header('Connection', 'keep-alive')
                        self.end_headers()
                        for event_type, data in sse_events:
                            line = f"event: {event_type}\\ndata: {json.dumps(data, ensure_ascii=False)}\\n\\n"
                            self.wfile.write(line.encode('utf-8'))
                            self.wfile.flush()
                        self.wfile.flush()
                        self.close_connection = True
                        log_info(f"Stream converted: {len(sse_events)} events for {resp_data.get('id','?')}")
                    except Exception as e:
                        log_error(f"Stream conversion failed: {e}, returning raw")
                        self.send_response(resp.status)
                        self.send_header('Content-Type', 'application/json')
                        self.send_header('Content-Length', str(len(resp_body)))
                        self.end_headers()
                        self.wfile.write(resp_body)
                else:
                    # 非 stream,直接返回
                    self.send_response(resp.status)
                    for k, v in resp.getheaders():
                        if k.lower() not in ('transfer-encoding', 'connection', 'content-length'):
                            self.send_header(k, v)
                    self.send_header('Content-Length', str(len(resp_body)))
                    self.end_headers()
                    self.wfile.write(resp_body)
                conn.close()
                return

            except urllib.error.HTTPError as e:
                err_body = e.read()
                self.send_response(e.code)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(err_body)))
                self.wfile.write(err_body)
                return
            except Exception as e:
                last_error = e
                log_error(f'Attempt {attempt + 1}/{max_retries} failed: {type(e).__name__}: {str(e)[:200]}')
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                continue

        err_msg = f'proxy error after {max_retries} retries: {type(last_error).__name__}: {str(last_error)[:200]}'
        log_error(err_msg)
        err_json = json.dumps({'error': err_msg}).encode()
        self.send_response(502)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(err_json)))
        self.end_headers()
        self.wfile.write(err_json)

    do_POST = do_GET = _p
    log_message = lambda *a: None

if __name__ == '__main__':
    s = http.server.ThreadingHTTPServer(('0.0.0.0', PORT), H)
    print('OK:{} (stream-fix v2)'.format(PORT), flush=True)
    s.serve_forever()
'''
    PROXY_PATH.write_text(new_code, encoding="utf-8")
    print(f"[3] 已写入修复版 (stream 转换)")


def step4_restart():
    print(f"[4] 重启 xunfei-proxy...")
    r = subprocess.run(["sudo", "systemctl", "restart", "xunfei-proxy"],
                       capture_output=True, text=True, timeout=15)
    if r.returncode != 0:
        print(f"    重启失败: {r.stderr}")
        return False
    time.sleep(2)
    r = subprocess.run(["systemctl", "is-active", "xunfei-proxy"],
                       capture_output=True, text=True, timeout=5)
    print(f"    状态: {r.stdout.strip()}")
    return r.stdout.strip() == "active"


def step5_test_stream():
    """测试 stream 模式"""
    print(f"\n[5] 测试 stream 模式...")
    import http.client
    conn = http.client.HTTPConnection("192.168.0.101", 18721, timeout=15)
    payload = json.dumps({
        "model": "xopglm52",
        "max_tokens": 50,
        "stream": True,
        "messages": [{"role": "user", "content": "回复OK"}]
    })
    headers = {"Content-Type": "application/json", "x-api-key": "test", "anthropic-version": "2023-06-01"}
    start = time.time()
    conn.request("POST", "/v1/messages", body=payload, headers=headers)
    resp = conn.getresponse()
    print(f"    HTTP {resp.status} ({round(time.time()-start, 2)}s)")
    data = resp.read()
    duration = round(time.time() - start, 2)
    text = data.decode("utf-8", errors="replace")
    print(f"    收到 {len(data)}B, {duration}s")
    print(f"    内容: {text[:500]}")
    conn.close()
    return resp.status == 200 and len(data) > 0, duration


def step6_test_claude():
    """测试 claude CLI"""
    print(f"\n[6] 测试 claude CLI (90s 超时)...")
    cmd = [
        "/usr/local/bin/claude",
        "--print",
        "--dangerously-skip-permissions",
        "--max-turns", "1",
        "--output-format", "text",
        "--",
        "回复OK两个字",
    ]
    start = time.time()
    try:
        r = subprocess.run(
            cmd, capture_output=True, text=True, timeout=90,
            encoding="utf-8", errors="replace",
            cwd=str(Path.home()), stdin=subprocess.DEVNULL,
        )
        duration = round(time.time() - start, 2)
        print(f"    返回码: {r.returncode}, 耗时: {duration}s")
        print(f"    stdout: {r.stdout[:300]}")
        if r.stderr:
            print(f"    stderr: {r.stderr[:300]}")
        return r.returncode == 0 and bool(r.stdout.strip()), duration
    except subprocess.TimeoutExpired:
        duration = round(time.time() - start, 2)
        print(f"    ❌ 90s 超时")
        return False, duration


if __name__ == "__main__":
    print("=" * 60)
    print("修复 xunfei-proxy stream 模式")
    print("=" * 60)
    step1_backup()
    step2_read_current()
    step3_write_fixed()
    if not step4_restart():
        print("\n❌ 重启失败")
        exit(1)
    stream_ok, stream_dur = step5_test_stream()
    if stream_ok:
        cli_ok, cli_dur = step6_test_claude()
        print("\n" + "=" * 60)
        if cli_ok:
            print(f"🎉🎉🎉 完全修复! claude CLI {cli_dur}s 秒回!")
        else:
            print(f"⚠️ stream 修好了({stream_dur}s),但 claude CLI 还卡")
        print("=" * 60)
    else:
        print("\n⚠️ stream 测试失败")
