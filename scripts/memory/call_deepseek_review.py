"""
DeepSeek V4 Pro 漏洞审查调用脚本

用途: 调用 DeepSeek API 对记忆系统优化方案进行严格审查
环境: Windows / PowerShell (用 python 命令运行)
"""

import json
import sys
from pathlib import Path

import requests

# ============== 路径配置 ==============
SCRIPT_DIR = Path(__file__).parent
ENV_PATHS = [
    Path(r"/home/simon/.hermes\.env"),
    Path(r"C:\Users\Administrator\.hermes\.env"),
]
PLAN_FILE = SCRIPT_DIR / "memory-optimization-plan-v1.md"
OUTPUT_FILE = SCRIPT_DIR / "memory-optimization-deepseek-review.md"

# ============== API 配置 ==============
API_URL = "https://maas-coding-api.cn-huabei-1.xf-yun.com/v2/chat/completions"
MODEL = "xopdeepseekv4pro"
TIMEOUT = 300
MAX_TOKENS = 4000

# ============== 审查要求 ==============
REVIEW_REQUIREMENTS = """请对该方案进行严格审查,输出中文。重点查以下几类问题:

1. 找逻辑漏洞(推理链跳跃): 方案中哪些推理链条断裂或跳跃?
2. 找边界条件(极端情况崩溃): 标签膨胀/空表/海量相似条目/时区/锁竞争等极端场景会崩吗?
3. 找数据风险(迁移/去重丢数据): 140 条数据迁移、LLM 去重合并可能丢哪些数据?
4. 找改A坏B(新表影响旧系统): 新建 policy_v2 会影响 Hermes daemon 自动归纳吗?影响 L1↔L3 断链修复吗?
5. 找死循环/超时(去重任务卡住): 闲置去重任务可能死循环? LLM 调用失败如何降级? 单次跑多久?
6. 找回滚方案(失败能否恢复): 迁移失败/去重失败后能回滚吗? policy_v2 损坏怎么办?
7. 评估标签路由 vs 向量检索的取舍: 标签路由需要人工打标签, 向量检索自动但不精准, 方案怎么平衡?
8. 评估闲置去重的 LLM 成本: 每天 LLM 调用次数估算, 单次 token 消耗, 月度成本数量级
9. 评估"30 天过渡期"是否合理: 双表并存 30 天够观察吗? 旧表什么时候真正停用?
10. 评估标签 JSON 字符串索引可行性: SQLite 对 TEXT LIKE '%xxx%' 查询性能如何? 是否需要反范式关联表?

请对每个发现评级: 🔴 Critical(阻塞性问题) / 🟡 Medium(应修复) / 🟢 Low(可优化)
最后给出总体评级(建议通过/建议修改后通过/建议重做)和 Top 3 关键发现摘要。
"""


def load_api_key():
    """从 .env 文件读 XFYUN1_API_KEY"""
    for env_path in ENV_PATHS:
        if not env_path.exists():
            continue
        try:
            content = env_path.read_text(encoding="utf-8")
        except Exception as e:
            print(f"[WARN] 读取 {env_path} 失败: {e}")
            continue
        for line in content.splitlines():
            line = line.strip()
            if line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            if key.strip() == "XFYUN1_API_KEY":
                value = value.strip().strip('"').strip("'")
                if value:
                    return value, env_path
    return None, None


def main():
    # 1. 读 API key
    api_key, env_path = load_api_key()
    if not api_key:
        print("[ERROR] 未在以下路径找到 XFYUN1_API_KEY:")
        for p in ENV_PATHS:
            print(f"  - {p}")
        print("请检查 .env 文件是否存在该变量。禁止硬编码 key。")
        sys.exit(1)
    print(f"[OK] 从 {env_path} 读到 API key (长度 {len(api_key)})")

    # 2. 读方案文件
    if not PLAN_FILE.exists():
        print(f"[ERROR] 方案文件不存在: {PLAN_FILE}")
        sys.exit(1)
    plan_text = PLAN_FILE.read_text(encoding="utf-8")
    print(f"[OK] 读到方案文件,共 {len(plan_text)} 字符 / {plan_text.count(chr(10))} 行")

    # 3. 构造 prompt
    system_prompt = (
        "You are the DeepSeek stability reviewer. "
        "Find ALL design flaws, logic gaps, data risks, and missing edge cases. "
        "Be strict but fair. 输出中文。"
    )
    user_message = f"""以下是需要审查的记忆系统优化方案全文:

```markdown
{plan_text}
```

{REVIEW_REQUIREMENTS}
"""

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        "max_tokens": MAX_TOKENS,
        "temperature": 0.3,
        "stream": False,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    # 4. 调用 API
    print(f"[INFO] 调用 DeepSeek API: model={MODEL}, timeout={TIMEOUT}s, max_tokens={MAX_TOKENS}")
    try:
        resp = requests.post(API_URL, headers=headers, json=payload, timeout=TIMEOUT)
    except requests.Timeout:
        print(f"[ERROR] 请求超时({TIMEOUT}s)")
        _write_error_output("请求超时", "API 调用在 {TIMEOUT} 秒内未返回".format(TIMEOUT=TIMEOUT))
        sys.exit(2)
    except requests.RequestException as e:
        print(f"[ERROR] 网络异常: {e}")
        _write_error_output("网络异常", str(e))
        sys.exit(3)

    print(f"[INFO] HTTP {resp.status_code}")
    if resp.status_code != 200:
        err_body = resp.text[:2000]
        print(f"[ERROR] 非 200 响应, body 前 2000 字符:\n{err_body}")
        _write_error_output(f"HTTP {resp.status_code}", err_body)
        sys.exit(4)

    # 5. 解析响应
    try:
        data = resp.json()
    except Exception as e:
        print(f"[ERROR] JSON 解析失败: {e}")
        _write_error_output("JSON 解析失败", resp.text[:2000])
        sys.exit(5)

    # 兼容 OpenAI 格式
    review_text = ""
    if "choices" in data and data["choices"]:
        msg = data["choices"][0].get("message", {})
        review_text = msg.get("content", "")
    elif "data" in data:
        review_text = json.dumps(data, ensure_ascii=False, indent=2)
    else:
        review_text = json.dumps(data, ensure_ascii=False, indent=2)

    if not review_text:
        print("[ERROR] 响应中未拿到 content")
        _write_error_output("空响应", json.dumps(data, ensure_ascii=False, indent=2)[:2000])
        sys.exit(6)

    print(f"[OK] 拿到审查报告, {len(review_text)} 字符")

    # 6. 写到文件
    usage = data.get("usage", {})
    header = [
        "# DeepSeek V4 Pro 漏洞审查报告",
        "",
        f"- 审查对象: `{PLAN_FILE.name}`",
        f"- 审查模型: `{MODEL}`",
        f"- 调用时间: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- Token 用量: prompt={usage.get('prompt_tokens', 'N/A')}, completion={usage.get('completion_tokens', 'N/A')}, total={usage.get('total_tokens', 'N/A')}",
        f"- max_tokens 设置: {MAX_TOKENS}",
        "",
        "---",
        "",
        review_text,
        "",
        "---",
        f"*报告由 call_deepseek_review.py 自动生成*",
    ]
    OUTPUT_FILE.write_text("\n".join(header), encoding="utf-8")
    print(f"[OK] 审查报告已写入: {OUTPUT_FILE}")

    # 7. 简短摘要
    print("\n" + "=" * 60)
    print("DeepSeek 审查摘要(前 1500 字符):")
    print("=" * 60)
    print(review_text[:1500])
    print("=" * 60)


def _write_error_output(reason: str, detail: str):
    """失败时也写一份错误报告文件,方便排查"""
    body = [
        "# DeepSeek 审查调用失败",
        "",
        f"- 失败原因: {reason}",
        f"- 时间: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- API: {API_URL}",
        f"- Model: {MODEL}",
        "",
        "## 错误详情",
        "```",
        detail,
        "```",
    ]
    try:
        OUTPUT_FILE.write_text("\n".join(body), encoding="utf-8")
        print(f"[INFO] 错误报告已写入: {OUTPUT_FILE}")
    except Exception as e:
        print(f"[WARN] 写错误报告失败: {e}")


if __name__ == "__main__":
    main()
