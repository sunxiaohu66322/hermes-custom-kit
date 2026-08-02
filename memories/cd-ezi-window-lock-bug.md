---
decayType: derived
---
## [易语言程序窗口锁死] 茄子工具箱采集完成后主窗口卡在最小化+禁用无法恢复

- 触发: 易语言程序(含_EL_HideOwner模态窗口)采集/处理完成后窗口不恢复，主窗口IsIconic=True+Enabled=False
- 判断: Get-Process确认进程Responding=True但ShowWindowAsync(RESTORE)返回False=程序WndProc拦截
- 行动: 数据已实时落盘CSV不会丢，强制结束进程重开即可；不要尝试API恢复(全部会被拒绝)
- 避坑: 试过的无效方案
  - ❌ ShowWindow/ShowWindowAsync(SW_RESTORE=9) -> 返回False，程序WndProc拦截
  - ❌ SetWindowPlacement(SW_SHOWNORMAL) -> 返回False，程序消息循环拒绝
  - ❌ SendMessage/PostMessage(WM_SYSCOMMAND, SC_RESTORE) -> 返回0，被忽略
  - ❌ EnableWindow(True) -> 改完立即被改回False
  - ❌ AttachThreadInput附加输入队列 -> 返回False附加失败
  - ❌ SwitchToThisWindow/BringWindowToTop/SetWindowPos -> 全部无效
  - ❌ WM_CLOSE to _EL_HideOwner -> 返回0无反应
  - ❌ keybd_event模拟Enter/Escape/Space -> 无隐藏对话框响应
- 详情->: 2026-07-31 茄子工具箱窗口锁死诊断全过程
