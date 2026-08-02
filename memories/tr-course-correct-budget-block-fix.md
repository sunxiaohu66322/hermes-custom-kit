---
name: tr-course-correct-budget-block-fix
description: course-correct exceeded 不 block 只通知,致 GLM-5.2 死循环 2868/300 仍跑;fix 在 __init__.py exceeded 分支补 return block
decayType: lesson
---

# 根因(2026-07-14 定位)

`I:\.hermes\plugins\course-correct\__init__.py` 的 `_on_pre_tool_call` 中,
budget_status == "exceeded" 分支**只 `cc.notify_owner()` 通知,没 `return {"action":"block"}`**。
hermes_cli/plugins.py:2161 dispatcher 早已支持 block,但这里不 return 它就只是日志。

观察证据:mrjmmha1wbpyie session 工具调用计数已 2868 次(预算 300),agent.log 里
18:14:35 API call #3 仍是 budget=3/500(对数器从 dispatch_metrics 累加,pre_tool_call 看到
的 2868 是另一处累计,但 exceeded 已成立),循环没中断。

# Fix(已落 commit 待重启生效)

在 exceeded 分支紧跟 notify_owner 后追加:
```python
# ponytail: exceeded 必须 block,否则模型继续死循环(已观察 2868/300 仍跑)
return {"action": "block", "message": msg}
```
warning 分支保持只通知不变。

# 验证

- `python -c "import ast; ast.parse(open(...__init__.py).read())"` → AST OK
- 已确认 _on_pre_tool_call 是 `pre_tool_call` hook(__init__.py:429 register_hook)
- dispatcher 在 hermes_cli/plugins.py:2161 确实消费 action=="block"

# 升级路径

重启 hermes(webui bridge PID 进程)令 plugin 模块重载 → 新 session 起来时
exceeded 立即 block。重启方式见 [[hermes-cli-path-and-terminal-fix]] 不用 nssm,
直接 Get-Process python 找 bridge 进程 PID 后按主人放权深度铁律处置。

关联 [[cc-codex-loop-guard]] (Codex 端的同类熔断器),[[Hermes 3号 Win103 bash cd bug]]。
