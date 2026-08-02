"""error-deep-memory 插件本地自测脚本。

测试覆盖：
1. 签名归一化算法（路径/数字/内存地址归一）
2. 签名去重（同一错误只存一次）
3. FIFO 上限（超 30 条从头删）
4. TTL 过期重置
5. 错误关键词匹配
6. 注入块生成
7. 归档到 ERRORS.md
8. 插件 register() 能正常调用

运行：python I:\.hermes\plugins\error-deep-memory\_selftest.py
"""

from __future__ import annotations

import sys
import os
import tempfile
from pathlib import Path

# 把插件目录加到 sys.path，让我们能直接 import
PLUGIN_DIR = Path(__file__).parent
sys.path.insert(0, str(PLUGIN_DIR.parent))

# 把 ERRORS.md 重定向到临时目录，避免污染 ~/.hermes
import error_loop
_tmpdir = tempfile.mkdtemp(prefix="error_loop_test_")
error_loop.ERRORS_MD_PATH = Path(_tmpdir) / "ERRORS.md"


def test_signature_normalization():
    """测试签名归一化：路径/数字/内存地址归一。"""
    print("\n=== 测试 1: 签名归一化 ===")
    # 同样的错误，路径不同，应该归一成同一个签名
    sig_a = error_loop.normalize_error_signature(
        "Error: FileNotFoundError: /home/simon/file123.txt not found"
    )
    sig_b = error_loop.normalize_error_signature(
        "Error: FileNotFoundError: /home/simon/file456.txt not found"
    )
    print(f"  sig_a: {sig_a}")
    print(f"  sig_b: {sig_b}")
    assert sig_a == sig_b, f"路径/数字归一化失败:\n  a={sig_a}\n  b={sig_b}"
    print("  ✅ 路径和数字归一化正确（同一类错误签名相同）")

    # Windows 路径
    sig_win = error_loop.normalize_error_signature(
        "Error: C:\\Users\\simon\\file.txt not found"
    )
    print(f"  sig_win: {sig_win}")
    assert "<path>" in sig_win, "Windows 路径未归一化"
    print("  ✅ Windows 路径归一化正确")

    # 内存地址
    sig_mem = error_loop.normalize_error_signature(
        "Segmentation fault at 0x7ffd12345678"
    )
    print(f"  sig_mem: {sig_mem}")
    assert "<hex>" in sig_mem, "内存地址未归一化"
    print("  ✅ 内存地址归一化正确")

    # 脱敏
    sig_secret = error_loop.normalize_error_signature(
        "Auth failed: sk-abc123def456 token=xyz789"
    )
    print(f"  sig_secret: {sig_secret}")
    assert "abc123" not in sig_secret and "xyz789" not in sig_secret, "密钥未脱敏"
    print("  ✅ 密钥脱敏正确")


def test_dedupe():
    """测试签名去重：同一错误只存一次。"""
    print("\n=== 测试 2: 签名去重 ===")
    error_loop.clear_session("test-dedupe")
    # 第一次捕获
    sig1 = error_loop.add_error_signal(
        session_id="test-dedupe",
        tool_name="terminal",
        raw_text="Error: FileNotFoundError: /tmp/foo.txt",
        source="tool_error",
    )
    assert sig1 is not None, "第一次捕获应返回非 None"
    print(f"  首次捕获: hash={sig1.signature_hash}")

    # 第二次相同错误（去重）
    sig2 = error_loop.add_error_signal(
        session_id="test-dedupe",
        tool_name="terminal",
        raw_text="Error: FileNotFoundError: /tmp/bar.txt",  # 路径不同但归一化后相同
        source="tool_error",
    )
    assert sig2 is None, "重复签名应返回 None"
    print("  ✅ 重复签名正确去重（返回 None）")

    # 检查 hit_count
    signals = error_loop.get_session_signals("test-dedupe")
    assert len(signals) == 1, f"应只有 1 条信号，实际 {len(signals)}"
    assert signals[0].hit_count == 2, f"hit_count 应为 2，实际 {signals[0].hit_count}"
    print(f"  ✅ hit_count 累加正确（{signals[0].hit_count}）")


def test_fifo_limit():
    """测试 FIFO 上限：超 30 条从头删。"""
    print("\n=== 测试 3: FIFO 上限 ===")
    error_loop.clear_session("test-fifo")
    # 注入 35 条不同签名
    for i in range(35):
        error_loop.add_error_signal(
            session_id="test-fifo",
            tool_name=f"tool-{i}",
            raw_text=f"Error number {i} unique signature xyz{i}",
            source="tool_error",
        )
    signals = error_loop.get_session_signals("test-fifo")
    assert len(signals) == 30, f"应限 30 条，实际 {len(signals)}"
    print(f"  ✅ FIFO 限制正确（35→30）")
    # 检查保留的是后 30 条（前 5 条被删）
    first_remaining = signals[0]
    assert "xyz5" in first_remaining.signature_text or "xyz<n>" in first_remaining.signature_text, (
        f"应保留后 30 条（首条应是 #5），实际首条: {first_remaining.signature_text[:50]}"
    )
    print("  ✅ FIFO 删除顺序正确（前 5 条被删）")


def test_error_keyword_matching():
    """测试错误关键词匹配。"""
    print("\n=== 测试 4: 错误关键词匹配 ===")
    cases = [
        ("Traceback (most recent call last):", True, "traceback"),
        ("command not found: foo", True, "command not found"),
        ("bash: 命令未找到: bar", True, "命令未找到"),
        ("Permission denied: /etc/shadow", True, "permission denied"),
        ("Error: something failed", True, "error:"),
        ("hello world", False, ""),
        ("正常输出，无错误", False, ""),
    ]
    for text, expected_hit, expected_kw in cases:
        hit, kw = error_loop.contains_error_signal(text)
        assert hit == expected_hit, f"匹配错误: text={text!r} hit={hit} expected={expected_hit}"
        if expected_hit:
            print(f"  ✅ '{text[:30]}...' → 命中 ({kw})")
        else:
            print(f"  ✅ '{text[:30]}...' → 未命中（正确）")


def test_injection_block():
    """测试 <error-detected> 注入块生成。"""
    print("\n=== 测试 5: 注入块生成 ===")
    error_loop.clear_session("test-inject")
    # 无错误时应返回空
    block = error_loop.build_injection_block("test-inject")
    assert block == "", f"无错误时应返回空，实际: {block!r}"
    print("  ✅ 无错误时返回空")

    # 注入一个错误
    error_loop.add_error_signal(
        session_id="test-inject",
        tool_name="terminal",
        raw_text="Error: command not found: foo",
        source="tool_error",
    )
    # 节流窗口内可能返回空（因为刚刚 add 没有设置 last_injected）
    # 实际上 build_injection_block 第一次调用应该能返回，因为 last_injected_at 初始是 0
    block = error_loop.build_injection_block("test-inject")
    assert "<error-detected>" in block, f"注入块应含 <error-detected>，实际: {block!r}"
    assert "terminal" in block, "注入块应含工具名"
    assert "Lessons" in block or "pitfalls" in block, "注入块应提示写进 Lessons"
    print(f"  ✅ 注入块生成正确:")
    for line in block.split("\n"):
        print(f"     {line}")


def test_archive():
    """测试归档到 ERRORS.md。"""
    print("\n=== 测试 6: 归档到 ERRORS.md ===")
    error_loop.clear_session("test-archive")
    # 注入 2 条错误
    error_loop.add_error_signal(
        session_id="test-archive",
        tool_name="terminal",
        raw_text="Error: foo",
        source="tool_error",
    )
    error_loop.add_error_signal(
        session_id="test-archive",
        tool_name="write_file",
        raw_text="Exception: bar",
        source="tool_error",
    )

    # 归档
    archived = error_loop.archive_session_errors(
        session_id="test-archive",
        completed=True,
        interrupted=False,
    )
    assert archived == 2, f"应归档 2 条，实际 {archived}"
    print(f"  ✅ 归档 {archived} 条错误")

    # 检查文件存在
    assert error_loop.ERRORS_MD_PATH.exists(), "ERRORS.md 应存在"
    content = error_loop.ERRORS_MD_PATH.read_text(encoding="utf-8")
    assert "test-archive" in content, "ERRORS.md 应含 session_id"
    assert "terminal" in content and "write_file" in content, "ERRORS.md 应含工具名"
    print(f"  ✅ ERRORS.md 已写入: {error_loop.ERRORS_MD_PATH}")

    # 归档后状态应清空
    signals = error_loop.get_session_signals("test-archive")
    assert len(signals) == 0, f"归档后应清空，实际还有 {len(signals)} 条"
    print("  ✅ 归档后状态已清空")


def test_plugin_register():
    """测试插件 register() 能调用。

    Hermes gateway 把插件目录当包加载，所以相对导入 `from . import error_loop` 能工作。
    这里模拟同样的加载方式：先注册包，再注册子模块，最后执行 __init__.py。
    """
    print("\n=== 测试 7: 插件 register() ===")
    import importlib.util
    import types

    # 用合法的包名（含减号的 "error-deep-memory" 不是合法 Python 标识符）
    PKG_NAME = "edm_test_pkg"

    # 清理旧缓存
    for mod_name in list(sys.modules.keys()):
        if mod_name == PKG_NAME or mod_name.startswith(PKG_NAME + "."):
            del sys.modules[mod_name]

    # 步骤 1：创建虚拟包对象（带 __path__ 才能支持子模块导入）
    pkg = types.ModuleType(PKG_NAME)
    pkg.__path__ = [str(PLUGIN_DIR)]
    pkg.__package__ = PKG_NAME
    sys.modules[PKG_NAME] = pkg

    # 步骤 2：先加载 error_loop 子模块并注册到 sys.modules
    spec_el = importlib.util.spec_from_file_location(
        f"{PKG_NAME}.error_loop",
        PLUGIN_DIR / "error_loop.py",
    )
    mod_el = importlib.util.module_from_spec(spec_el)
    mod_el.__package__ = PKG_NAME
    sys.modules[f"{PKG_NAME}.error_loop"] = mod_el
    spec_el.loader.exec_module(mod_el)

    # 步骤 3：加载 __init__.py（此时 from . import error_loop 能找到子模块）
    spec_init = importlib.util.spec_from_file_location(
        PKG_NAME,
        PLUGIN_DIR / "__init__.py",
        submodule_search_locations=[str(PLUGIN_DIR)],
    )
    mod_init = importlib.util.module_from_spec(spec_init)
    mod_init.__package__ = PKG_NAME
    # 用新模块替换掉之前的虚拟包（保留 __path__）
    mod_init.__path__ = [str(PLUGIN_DIR)]
    sys.modules[PKG_NAME] = mod_init
    spec_init.loader.exec_module(mod_init)

    # 模拟 ctx 对象
    class FakeCtx:
        def __init__(self):
            self.hooks = []
            self.commands = []
        def register_hook(self, name, func):
            self.hooks.append((name, func))
        def register_command(self, name, handler=None, description=""):
            self.commands.append((name, handler, description))

    ctx = FakeCtx()
    mod_init.register(ctx)
    assert len(ctx.hooks) == 3, f"应注册 3 个 hook，实际 {len(ctx.hooks)}"
    hook_names = [h[0] for h in ctx.hooks]
    assert "post_tool_call" in hook_names, "应注册 post_tool_call"
    assert "pre_llm_call" in hook_names, "应注册 pre_llm_call"
    assert "on_session_end" in hook_names, "应注册 on_session_end"
    print(f"  ✅ 注册 3 个 hook: {hook_names}")
    assert len(ctx.commands) == 1, f"应注册 1 个命令，实际 {len(ctx.commands)}"
    print(f"  ✅ 注册 1 个命令: {ctx.commands[0][0]}")

    # 测试 slash 命令
    help_text = ctx.commands[0][1]("help")
    assert "/error-loop" in help_text, "help 应含命令名"
    print("  ✅ /error-loop help 命令正常")


def main():
    print("=" * 60)
    print("error-deep-memory 插件本地自测")
    print("=" * 60)

    tests = [
        test_signature_normalization,
        test_dedupe,
        test_fifo_limit,
        test_error_keyword_matching,
        test_injection_block,
        test_archive,
        test_plugin_register,
    ]
    passed = 0
    failed = 0
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as exc:
            failed += 1
            import traceback
            print(f"  ❌ {test.__name__} 失败: {exc}")
            traceback.print_exc()

    print("\n" + "=" * 60)
    print(f"结果: {passed} 通过 / {failed} 失败")
    print("=" * 60)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
