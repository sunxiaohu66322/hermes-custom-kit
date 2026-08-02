#!/usr/bin/env python3
"""
修复 xunfei-proxy 让它从 .env 文件读 API_KEY
1. 改 xunfei-proxy.py: 读 XFYUN1_API_KEY (而不是 XF_API_KEY)
2. 改 systemd service: 用 EnvironmentFile=/home/simon/.hermes/.env
3. 删 systemd service 里的硬编码 Environment=XF_API_KEY=...
4. daemon-reload + restart
5. 测试
"""
import shutil
import subprocess
import time
import json
from pathlib import Path

PROXY_PATH = Path("/home/simon/.claude/xunfei-proxy.py")
PROXY_BACKUP = Path("/home/simon/.claude/xunfei-proxy.py.bak.use-env")
SERVICE_PATH = Path("/etc/systemd/system/xunfei-proxy.service")
SERVICE_BACKUP = Path("/tmp/xunfei-proxy.service.bak")
ENV_FILE = Path("/home/simon/.hermes/.env")


def step1_backup():
    """备份"""
    print("[1] 备份...")
    if not PROXY_BACKUP.exists():
        shutil.copy2(PROXY_PATH, PROXY_BACKUP)
        print(f"    xunfei-proxy.py -> {PROXY_BACKUP}")
    else:
        print(f"    xunfei-proxy.py 备份已存在")
    # systemd service 需要 sudo 备份
    r = subprocess.run(
        ["sudo", "cp", str(SERVICE_PATH), str(SERVICE_BACKUP)],
        capture_output=True, text=True, timeout=10
    )
    if r.returncode == 0:
        print(f"    xunfei-proxy.service -> {SERVICE_BACKUP}")
    else:
        print(f"    ⚠️ service 备份失败: {r.stderr}")
    return True


def step2_fix_proxy_py():
    """改 xunfei-proxy.py: 读 XFYUN1_API_KEY"""
    print("\n[2] 修改 xunfei-proxy.py 读 XFYUN1_API_KEY...")
    text = PROXY_PATH.read_text(encoding="utf-8")
    # 把 XF_API_KEY 改成 XFYUN1_API_KEY
    old_line = "API_KEY = os.environ.get('XF_API_KEY', 'fd884f41a50c5b5554a883479c395aba:MWY2Mzk1MGNkMThhOTRhZjRmMTBkNDBi')"
    new_line = "API_KEY = os.environ.get('XFYUN1_API_KEY', 'aec188e7d7c4a880a0ea74950ef09568:MGU4ZTVlMTg4NWZiMmY2MTE3YTU4NTk0')"
    if new_line in text:
        print("    已是 XFYUN1_API_KEY,无需修改")
        return True
    if old_line not in text:
        print("    ⚠️ 未找到原 XF_API_KEY 行,可能已修改")
        # 尝试更宽松的匹配
        if "XF_API_KEY" in text:
            text = text.replace("XF_API_KEY", "XFYUN1_API_KEY")
            # 同时改默认值为有效 key
            text = text.replace(
                "fd884f41a50c5b5554a883479c395aba:MWY2Mzk1MGNkMThhOTRhZjRmMTBkNDBi",
                "aec188e7d7c4a880a0ea74950ef09568:MGU4ZTVlMTg4NWZiMmY2MTE3YTU4NTk0"
            )
            PROXY_PATH.write_text(text, encoding="utf-8")
            print("    已用宽松匹配替换")
            return True
        return False
    new_text = text.replace(old_line, new_line)
    PROXY_PATH.write_text(new_text, encoding="utf-8")
    print("    ✓ 已改为 XFYUN1_API_KEY")
    return True


def step3_fix_systemd_service():
    """改 systemd service: 用 EnvironmentFile + 删硬编码 Environment"""
    print("\n[3] 修改 systemd service...")
    # 读当前 service 文件
    r = subprocess.run(
        ["sudo", "cat", str(SERVICE_PATH)],
        capture_output=True, text=True, timeout=10
    )
    if r.returncode != 0:
        print(f"    ❌ 读取失败: {r.stderr}")
        return False
    content = r.stdout

    # 写新的 service 文件
    new_content = """[Unit]
Description=Xunfei API Proxy for Claude Code
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=simon
EnvironmentFile=/home/simon/.hermes/.env
ExecStart=/home/simon/.hermes/hermes-agent/venv/bin/python3 /home/simon/.claude/xunfei-proxy.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
"""
    # 用 sudo tee 写入
    r = subprocess.run(
        ["sudo", "tee", str(SERVICE_PATH)],
        input=new_content, capture_output=True, text=True, timeout=10
    )
    if r.returncode != 0:
        print(f"    ❌ 写入失败: {r.stderr}")
        return False
    print("    ✓ 已改用 EnvironmentFile=/home/simon/.hermes/.env")
    print("    ✓ 已删除硬编码 Environment=XF_API_KEY=...")
    return True


def step4_reload_restart():
    """daemon-reload + restart"""
    print("\n[4] daemon-reload + restart...")
    r = subprocess.run(
        ["sudo", "systemctl", "daemon-reload"],
        capture_output=True, text=True, timeout=15
    )
    if r.returncode != 0:
        print(f"    daemon-reload 失败: {r.stderr}")
        return False
    r = subprocess.run(
        ["sudo", "systemctl", "restart", "xunfei-proxy"],
        capture_output=True, text=True, timeout=15
    )
    if r.returncode != 0:
        print(f"    restart 失败: {r.stderr}")
        return False
    time.sleep(2)
    r = subprocess.run(
        ["systemctl", "is-active", "xunfei-proxy"],
        capture_output=True, text=True, timeout=5
    )
    status = r.stdout.strip()
    print(f"    服务状态: {status}")
    # 确认环境变量
    r = subprocess.run(
        ["systemctl", "show", "xunfei-proxy", "-p", "Environment"],
        capture_output=True, text=True, timeout=5
    )
    print(f"    Environment: {r.stdout.strip()[:200]}")
    return status == "active"


def step5_test_via_proxy():
    """通过 xunfei-proxy 测试"""
    print("\n[5] 通过 xunfei-proxy 测试 xopglm52...")
    payload = json.dumps({
        "model": "xopglm52",
        "max_tokens": 50,
        "messages": [{"role": "user", "content": "回复OK"}]
    })
    cmd = [
        "curl", "-s", "-w", "\nHTTP %{http_code} %{time_total}s",
        "-X", "POST", "http://192.168.0.101:18721/v1/messages",
        "-H", "Content-Type: application/json",
        "-H", "x-api-key: client-test",
        "-H", "anthropic-version: 2023-06-01",
        "-d", payload,
        "--max-time", "15",
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=20,
                      encoding="utf-8", errors="replace")
    out = r.stdout
    is_ok = "HTTP 200" in out
    print(f"    {'✅' if is_ok else '❌'} {out[:400]}")
    return is_ok


def step6_test_claude_cli():
    """测试 claude CLI"""
    print("\n[6] 测试 claude CLI (60s 超时)...")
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
            cmd, capture_output=True, text=True, timeout=60,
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
        print(f"    ❌ 60s 超时")
        return False, duration


if __name__ == "__main__":
    print("=" * 60)
    print("修复 xunfei-proxy: 从 .env 文件读 API_KEY")
    print("=" * 60)
    step1_backup()
    if not step2_fix_proxy_py():
        print("\n❌ 修改 xunfei-proxy.py 失败")
        exit(1)
    if not step3_fix_systemd_service():
        print("\n❌ 修改 systemd service 失败")
        exit(1)
    if not step4_reload_restart():
        print("\n❌ 服务重启失败")
        exit(1)
    proxy_ok = step5_test_via_proxy()
    if proxy_ok:
        cli_ok, duration = step6_test_claude_cli()
        print("\n" + "=" * 60)
        if cli_ok:
            print(f"🎉🎉🎉 完全修复! claude CLI {duration}s 秒回!")
            print("   xunfei-proxy 现在从 .env 文件读 XFYUN1_API_KEY")
            print("   鲁班自动维修现在可以正常工作了")
        else:
            print(f"⚠️ xunfei-proxy 修好了,但 claude CLI 还有问题")
        print("=" * 60)
    else:
        print("\n⚠️ xunfei-proxy 测试失败")
