#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""validate_capsule.py — 记忆胶囊格式校验器（铁律的执行层）

AI 写记忆前必须先跑此脚本。校验不过则拒绝写入。
这是对抗"纯文本指令遵循度仅60-70%"问题的强制闸门。

用法:
    python validate_capsule.py <胶囊.md>            # 校验文件中所有胶囊块
    type file.md | python validate_capsule.py --stdin   # 从stdin读

退出码: 0=通过, 1=胶囊格式错误, 2=用法错误

非胶囊块（规则/铁律文件，没有「触发」「行动」字段）自动跳过。
"""
import sys
import re
import argparse
from pathlib import Path

# 单条胶囊体字节上限。中文3字节/字，800字节≈270字，
# 足够装触发/判断/行动 + 3-4条避坑。超长必须下沉详情层。
MAX_CAPSULE_BYTES = 800

# 必须字段：缺任一就 FAIL
REQUIRED_FIELDS = ["触发", "行动"]
# 建议字段：缺了只 WARN 不阻断
RECOMMENDED_FIELDS = ["判断", "避坑", "详情"]

CAPSULE_HEADER_RE = re.compile(r"^##\s+\[(.+?)\]\s*(.*)$")


def parse_capsules(content):
    """从markdown提取所有 ## 块。返回 [(keyword, title, body_lines), ...]

    跳过 ``` 代码围栏内的内容（避免把展示用的胶囊模板误判为真胶囊）。
    """
    lines = content.splitlines()
    capsules = []
    i = 0
    in_fence = False
    while i < len(lines):
        line = lines[i]
        # 代码围栏开关（``` 或 ~~~）
        stripped = line.lstrip()
        if stripped[:3] in ("```", "~~~"):
            in_fence = not in_fence
            i += 1
            continue
        if not in_fence:
            m = CAPSULE_HEADER_RE.match(line)
            if m:
                keyword = m.group(1).strip()
                title = m.group(2).strip()
                body = []
                i += 1
                while i < len(lines) and not lines[i].startswith("## "):
                    # 遇到代码围栏也要同步跟踪，避免围栏跨胶囊
                    if lines[i].lstrip()[:3] in ("```", "~~~"):
                        in_fence = not in_fence
                    body.append(lines[i])
                    i += 1
                capsules.append((keyword, title, body))
                continue
        i += 1
    return capsules


def is_capsule_block(body_lines):
    """判断 ## 块是否为胶囊（含触发+行动字段）。规则文件自动跳过。"""
    body = "\n".join(body_lines)
    return "触发" in body and "行动" in body


def validate_one(keyword, title, body_lines, errors, warnings):
    """校验单个胶囊。errors 阻断，warnings 仅提示。"""
    body = "\n".join(body_lines)
    body_bytes = len(body.encode("utf-8"))

    if body_bytes > MAX_CAPSULE_BYTES:
        errors.append(
            f"[{keyword}] 胶囊体 {body_bytes}字节 > {MAX_CAPSULE_BYTES}上限。"
            f"把长脚本/代码移到「详情→」指向的文件。"
        )

    for field in REQUIRED_FIELDS:
        if not re.search(rf"{field}\s*[:：]", body):
            errors.append(f"[{keyword}] 缺少必须字段「{field}:」")

    for field in RECOMMENDED_FIELDS:
        # 详情字段兼容三种写法: 详情-> / 详情→ / 详情:
        if field == "详情":
            if not re.search(r"详情[-→>]\s*[:：]?\s*\S|详情\s*[:：]\s*\S", body):
                warnings.append(f"[{keyword}] 建议补充「{field}:」字段")
        elif not re.search(rf"{field}\s*[:：]", body):
            warnings.append(f"[{keyword}] 建议补充「{field}:」字段")

    # 详情指针格式检查（防止绝对路径指针断裂）
    detail_match = re.search(r"详情[→>]\s*[:：]?\s*(.+)", body)
    if detail_match:
        pointer = detail_match.group(1).strip()
        if not pointer:
            errors.append(f"[{keyword}] 「详情→」指针为空")
        elif pointer[:3] in ("C:\\", "D:\\", "E:\\", "G:\\", "H:\\", "I:\\") \
                or pointer.startswith(("/home", "/Users", "/c/")):
            errors.append(
                f"[{keyword}] 详情指针禁止用绝对路径({pointer[:30]}...)。"
                f"用 memos:tr_<id> 或相对 memories/ 的路径。"
            )


def main():
    ap = argparse.ArgumentParser(description="记忆胶囊格式校验器")
    ap.add_argument("file", nargs="?", help="待校验的 .md 文件")
    ap.add_argument("--stdin", action="store_true", help="从stdin读取")
    args = ap.parse_args()

    if args.stdin:
        content = sys.stdin.read()
        fname = "<stdin>"
    elif args.file:
        p = Path(args.file)
        if not p.exists():
            print(f"ERROR: 文件不存在: {p}", file=sys.stderr)
            return 2
        content = p.read_text(encoding="utf-8")
        fname = str(p)
    else:
        ap.error("需要提供文件或 --stdin")

    capsules = parse_capsules(content)

    capsule_count = 0
    all_errors, all_warnings = [], []
    for keyword, title, body in capsules:
        if not is_capsule_block(body):
            continue
        capsule_count += 1
        validate_one(keyword, title, body, all_errors, all_warnings)

    if capsule_count == 0:
        print(f"OK（无胶囊块）: {fname} — 非胶囊文件，跳过。")
        return 0

    for w in all_warnings:
        print(f"WARN: {w}", file=sys.stderr)

    if all_errors:
        print(f"FAIL: {fname} — {capsule_count}个胶囊, {len(all_errors)}处错误:",
              file=sys.stderr)
        for e in all_errors:
            print(f"  ❌ {e}", file=sys.stderr)
        return 1

    print(f"PASS: {fname} — {capsule_count}个胶囊全部合规 ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
