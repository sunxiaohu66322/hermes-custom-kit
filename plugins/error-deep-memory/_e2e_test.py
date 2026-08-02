"""端到端模拟测试 — 直接调用钩子函数验证错误闭环。

模拟 Hermes gateway 调用 3 个钩子的完整流程：
1. post_tool_call 捕获工具报错
2. pre_llm_call 注入 <error-detected> 提醒块
3. on_session_end 归档到 ERRORS.md + 清空状态

不消耗 API 配额，直接在 101 节点 Python 环境跑。
"""

from __future__ import annotations

import importlib
import importlib.util
import logging
import os
import sys
import time
from pathlib import Path

# 配置日志，能看到 [error-loop] 捕获日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("e2e_test")

# ---------------------------------------------------------------------------
# 1. 加载插件模块（模拟 Hermes gateway 的插件加载机制）
# ---------------------------------------------------------------------------

PLUGIN_DIR = Path(__file__).parent
PKG_NAME = "edm_e2e_pkg"  # 临时包名，避免和 hermes_plugins.error_deep_memory 冲突


def load_plugin():
    """模拟 gateway 加载插件：先注册虚拟包，再加载 error_loop 子模块，最后加载 __init__。"""
    # 创建虚拟包对象
    import types
    pkg = types.ModuleType(PKG_NAME)
    pkg.__path__ = [str(PLUGIN_DIR)]
    pkg.__package__ = PKG_NAME
    sys.modules[PKG_NAME] = pkg

    # 先加载 error_loop 子模块（__init__.py 里 from . import error_loop 依赖它）
    spec_el = importlib.util.spec_from_file_location(
        f"{PKG_NAME}.error_loop",
        PLUGIN_DIR / "error_loop.py",
    )
    mod_el = importlib.util.module_from_spec(spec_el)
    sys.modules[f"{PKG_NAME}.error_loop"] = mod_el
    spec_el.loader.exec_module(mod_el)

    # 再加载 __init__.py
    spec_init = importlib.util.spec_from_file_location(
        PKG_NAME,
        PLUGIN_DIR / "__init__.py",
    )
    mod_init = importlib.util.module_from_spec(spec_init)
    sys.modules[PKG_NAME] = mod_init
    spec_init.loader.exec_module(mod_init)
    return mod_init, mod_el


print("=" * 70)
print("端到端模拟测试：错误闭环插件")
print("=" * 70)

plugin_mod, loop_mod = load_plugin()
print(f"[OK] 插件加载成功：{plugin_mod.__name__}")
print(f"[OK] error_loop 模块：{loop_mod.__name__}")

# ---------------------------------------------------------------------------
# 2. 模拟 register(ctx) 调用，验证注册逻辑
# ---------------------------------------------------------------------------


class FakeCtx:
    """模拟 Hermes 的插件注册上下文。"""

    def __init__(self):
        self.hooks = {}
        self.commands = {}

    def register_hook(self, name, handler):
        self.hooks[name] = handler

    def register_command(self, name, handler, description=""):
        self.commands[name] = {"handler": handler, "description": description}


ctx = FakeCtx()
plugin_mod.register(ctx)
print(f"[OK] register() 成功：hooks={list(ctx.hooks.keys())} commands={list(ctx.commands.keys())}")
assert "post_tool_call" in ctx.hooks, "post_tool_call 钩子未注册"
assert "pre_llm_call" in ctx.hooks, "pre_llm_call 钩子未注册"
assert "on_session_end" in ctx.hooks, "on_session_end 钩子未注册"
assert "error-loop" in ctx.commands, "/error-loop 命令未注册"
print("[OK] 3 个钩子 + 1 个 slash 命令全部注册")

# ---------------------------------------------------------------------------
# 3. 测试 1：模拟 post_tool_call 捕获工具报错（error 字段非空）
# ---------------------------------------------------------------------------

print("\n--- 测试 1：post_tool_call 捕获工具直接报错 ---")
SID = "e2e-test-session-001"

# 清空可能残留的状态
loop_mod.clear_session(SID)

# 模拟工具报错：error 字段非空
ctx.hooks["post_tool_call"](
    tool_name="terminal",
    args={"command": "nonexistent_cmd_xyz_123"},
    result=None,
    session_id=SID,
    error="bash: nonexistent_cmd_xyz_123: command not found",
)

signals = loop_mod.get_session_signals(SID)
assert len(signals) == 1, f"期望 1 条信号，实际 {len(signals)}"
sig = signals[0]
print(f"[OK] 捕获到错误信号：tool={sig.tool_name} src={sig.source}")
print(f"     hash={sig.signature_hash}")
print(f"     sig={sig.signature_text[:80]}")
assert sig.source == "tool_error", f"期望 source=tool_error，实际 {sig.source}"
assert sig.tool_name == "terminal", f"期望 tool=terminal，实际 {sig.tool_name}"

# ---------------------------------------------------------------------------
# 4. 测试 2：模拟 post_tool_call 捕获工具输出含错误关键词
# ---------------------------------------------------------------------------

print("\n--- 测试 2：post_tool_call 捕获工具输出含错误关键词 ---")
ctx.hooks["post_tool_call"](
    tool_name="read_file",
    args={"path": "/nonexistent/file.txt"},
    result="Error: No such file or directory: '/nonexistent/file.txt'",
    session_id=SID,
    error=None,
)

signals = loop_mod.get_session_signals(SID)
assert len(signals) == 2, f"期望 2 条信号，实际 {len(signals)}"
print(f"[OK] 第二个错误信号已捕获，当前共 {len(signals)} 条")

# ---------------------------------------------------------------------------
# 5. 测试 3：模拟重复错误（去重命中，hit_count+1）
# ---------------------------------------------------------------------------

print("\n--- 测试 3：重复错误签名去重 ---")
ctx.hooks["post_tool_call"](
    tool_name="terminal",
    args={"command": "nonexistent_cmd_xyz_123"},
    result=None,
    session_id=SID,
    error="bash: nonexistent_cmd_xyz_123: command not found",
)

signals = loop_mod.get_session_signals(SID)
assert len(signals) == 2, f"去重后应仍为 2 条，实际 {len(signals)}"
# 找到第一条，检查 hit_count
terminal_sig = [s for s in signals if s.tool_name == "terminal"][0]
assert terminal_sig.hit_count == 2, f"期望 hit_count=2，实际 {terminal_sig.hit_count}"
print(f"[OK] 重复错误已去重，hit_count={terminal_sig.hit_count}")

# ---------------------------------------------------------------------------
# 6. 测试 4：模拟 pre_llm_call 注入提醒块
# ---------------------------------------------------------------------------

print("\n--- 测试 4：pre_llm_call 注入 <error-detected> 提醒块 ---")
# 第一次调用应该返回注入块
result = ctx.hooks["pre_llm_call"](
    session_id=SID,
    user_message="继续干活",
)
assert result is not None, "pre_llm_call 应返回注入块"
assert "context" in result, "返回的 dict 应包含 context 键"
block = result["context"]
print("[OK] 注入块已生成：")
for line in block.split("\n"):
    print(f"     {line}")
assert "<error-detected>" in block, "注入块应包含 <error-detected> 标签"
assert "terminal" in block, "注入块应包含 terminal 工具名"
assert "read_file" in block or "Error" in block, "注入块应包含错误信息"

# 5 秒节流测试：立即再调一次应该返回 None
result2 = ctx.hooks["pre_llm_call"](
    session_id=SID,
    user_message="再干一次",
)
assert result2 is None, "5 秒节流内应返回 None"
print("[OK] 5 秒节流生效，第二次调用返回 None")

# ---------------------------------------------------------------------------
# 7. 测试 5：模拟 on_session_end 归档到 ERRORS.md
# ---------------------------------------------------------------------------

print("\n--- 测试 5：on_session_end 归档到 ERRORS.md ---")
errors_md = loop_mod.ERRORS_MD_PATH
# 记录归档前的文件状态
existed_before = errors_md.exists()
size_before = errors_md.stat().st_size if existed_before else 0
print(f"     归档前：ERRORS.md 存在={existed_before} 大小={size_before}字节")

ctx.hooks["on_session_end"](
    session_id=SID,
    completed=True,
    interrupted=False,
)

# 验证文件已写入
assert errors_md.exists(), f"ERRORS.md 应已创建：{errors_md}"
size_after = errors_md.stat().st_size
assert size_after > size_before, f"ERRORS.md 大小应增加：{size_before} → {size_after}"
print(f"[OK] ERRORS.md 已更新：{size_before} → {size_after} 字节")
print(f"     路径：{errors_md}")

# 验证状态已清空（反思成功后清空）
signals_after = loop_mod.get_session_signals(SID)
assert len(signals_after) == 0, f"归档后状态应清空，实际还有 {len(signals_after)} 条"
print("[OK] 归档后状态已清空（OpenClaw reflection 后 delete 同款）")

# ---------------------------------------------------------------------------
# 8. 测试 6：/error-loop slash 命令
# ---------------------------------------------------------------------------

print("\n--- 测试 6：/error-loop slash 命令 ---")
# 先注入一个测试错误
help_text = ctx.commands["error-loop"]["handler"]("help")
assert "error-loop" in help_text, "help 文本应包含 error-loop"
print("[OK] /error-loop help 正常")

test_result = ctx.commands["error-loop"]["handler"]("test")
print(f"[OK] /error-loop test: {test_result}")

status_result = ctx.commands["error-loop"]["handler"]("status")
print(f"[OK] /error-loop status: {status_result}")

list_result = ctx.commands["error-loop"]["handler"]("list")
print(f"[OK] /error-loop list: {list_result}")

clear_result = ctx.commands["error-loop"]["handler"]("clear")
print(f"[OK] /error-loop clear: {clear_result}")

# 清空后状态应为空
status_after = ctx.commands["error-loop"]["handler"]("status")
assert "无错误信号" in status_after, "清空后应显示无错误信号"
print("[OK] 清空后状态为空")

# ---------------------------------------------------------------------------
# 9. 总结
# ---------------------------------------------------------------------------

print("\n" + "=" * 70)
print("✅ 端到端模拟测试全部通过！")
print("=" * 70)
print("测试覆盖：")
print("  1. 插件加载 + register() 注册 3 钩子 + 1 命令")
print("  2. post_tool_call 捕获工具直接报错 (error 字段)")
print("  3. post_tool_call 捕获工具输出含错误关键词 (result 文本)")
print("  4. 重复错误签名去重 (hit_count+1)")
print("  5. pre_llm_call 注入 <error-detected> 提醒块")
print("  6. pre_llm_call 5 秒节流")
print("  7. on_session_end 归档到 ERRORS.md + 清空状态")
print("  8. /error-loop help|test|status|list|clear 命令")
print(f"\nERRORS.md 路径：{errors_md}")
print(f"ERRORS.md 大小：{errors_md.stat().st_size} 字节")
print("\n结论：错误闭环算法在 101 节点 Python 环境下工作正常。")
print("      剩余未验证项：gateway 实际调用钩子的端到端流程（需 hermes -z 触发真实工具报错）")
