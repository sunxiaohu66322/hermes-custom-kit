#!/usr/bin/env python3
"""
修复 xunfei-proxy.py 的 API_KEY
把无效的 KEY_B (fd884f41...) 替换成有效的 KEY_A (aec188e7...)
然后重启 xunfei-proxy 服务
"""
import shutil
import subprocess
import time
from pathlib import Path

PROXY_PATH = Path("/home/simon/.claude/xunfei-proxy.py")
BACKUP_PATH = Path("/home/simon/.claude/xunfei-proxy.py.bak.fix-key")

# 无效 key (xunfei-proxy 当前用的)
KEY_B_BAD = "fd884f41a50c5b5554a883479c395aba:MWY2Mzk1MGNkMThhOTRhZjRmMTBkNDBi"
# 有效 key (settings.json 用的,记忆库指定的)
KEY_A_GOOD = "aec188e7d7c4a880a0ea74950ef09568:MGU4ZTVlMTg4NWZiMmY2MTE3YTU4NTk0"


def step1_backup():
    """备份"""
    if BACKUP_PATH.exists():
        print(f"[1] 备份已存在: {BACKUP_PATH}")
        return
    shutil.copy2(PROXY_PATH, BACKUP_PATH)
    print(f"[1] 已备份: {PROXY_PATH} -> {BACKUP_PATH}")


def step2_fix_key():
    """替换 API_KEY"""
    text = PROXY_PATH.read_text(encoding="utf-8")
    if KEY_A_GOOD in text:
        print(f"[2] API_KEY 已是有效的 KEY_A,无需修改")
        return False
    if KEY_B_BAD not in text:
        print(f"[2] ⚠️ 警告: 未找到 KEY_B,可能已被修改")
        return False
    new_text = text.replace(KEY_B_BAD, KEY_A_GOOD)
    PROXY_PATH.write_text(new_text, encoding="utf-8")
    print(f"[2] 已替换 API_KEY: KEY_B(无效) -> KEY_A(有效)")
    return True


def step3_verify():
    """验证修改结果"""
    text = PROXY_PATH.read_text(encoding="utf-8")
    if KEY_A_GOOD in text:
        print(f"[3] ✅ 验证通过: xunfei-proxy.py 已使用 KEY_A")
        return True
    else:
        print(f"[3] ❌ 验证失败: KEY_A 未写入")
        return False


def step4_restart_service():
    """重启 xunfei-proxy 服务"""
    print(f"[4] 重启 xunfei-proxy 服务...")
    r = subprocess.run(
        ["sudo", "systemctl", "restart", "xunfei-proxy"],
        capture_output=True, text=True, timeout=15
    )
    if r.returncode != 0:
        print(f"[4] 重启失败: {r.stderr}")
        return False
    time.sleep(2)
    # 检查状态
    r = subprocess.run(
        ["systemctl", "is-active", "xunfei-proxy"],
        capture_output=True, text=True, timeout=5
    )
    status = r.stdout.strip()
    print(f"[4] 服务状态: {status}")
    return status == "active"


def step5_test_via_proxy():
    """通过 xunfei-proxy 测试 (用 xopglm52 模型)"""
    import json
    print(f"[5] 通过 xunfei-proxy 测试 xopglm52...")
    payload = json.dumps({
        "model": "xopglm52",
        "max_tokens": 50,
        "messages": [{"role": "user", "content": "回复OK"}]
    })
    cmd = [
        "curl", "-s", "-w", "\nHTTP %{http_code} %{time_total}s",
        "-X", "POST", "http://192.168.0.101:18721/v1/messages",
        "-H", "Content-Type: application/json",
        "-H", "x-api-key: test-client-key",  # 客户端传啥都行,会被 proxy 覆盖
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
    """测试 claude CLI 能否秒回"""
    print(f"\n[6] 测试 claude CLI (60s 超时)...")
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
    print("修复 xunfei-proxy API_KEY")
    print("=" * 60)
    step1_backup()
    changed = step2_fix_key()
    verified = step3_verify()
    if not verified:
        print("\n❌ 验证失败,退出")
        exit(1)
    svc_ok = step4_restart_service()
    if not svc_ok:
        print("\n❌ 服务重启失败,退出")
        exit(1)
    proxy_ok = step5_test_via_proxy()
    if proxy_ok:
        cli_ok, duration = step6_test_claude_cli()
        print("\n" + "=" * 60)
        if cli_ok:
            print(f"🎉🎉🎉 完全修复! claude CLI {duration}s 秒回!")
            print("   鲁班自动维修现在可以正常工作了")
        else:
            print(f"⚠️ xunfei-proxy 修好了,但 claude CLI 还有问题")
        print("=" * 60)
    else:
        print("\n⚠️ xunfei-proxy 测试失败,需要进一步排查")
