---
decayType: derived
---
# qiezi-collector-mtop-and-settings-save

## 茄子采集器工作原理(答疑)
茄子采集器(qiezi_tab3_extract)的采集走的是 **mtop API** 方式,不是模拟人在浏览器页面打字搜索/翻页。
- 日志特征: `[mtop] 用浏览器 fetch 调 mtop API (跟茄子原版一样)`
- 浏览器页面看起来静止不动是**正常的**,搜索动作在后台 JS fetch 层完成,不渲染到页面
- 数据是 mtop 返回的 JSON,不是页面 DOM 提取
- 产出CSV在 `导出数据管理/模拟版-爆款采集/全部数据/` 和 `符合要求/` 目录
- 固化规则: 只采淘宝(item.taobao.com) | 价格200-5000 | 每页停留20-30秒 | CSV只存链接
- 路径: `I:\simonapp\qiezi_tab3_extract\`, GUI入口: `gui_main.py` (PySide6)

## 设置保存功能(2026-07-20新增)
原问题: 关键词/标题黑名单等界面输入,关软件就丢。
修复: `gui_main.py` 加 `_save_settings()`/`_load_settings()`/`_on_save_settings()`:
- 存到 `settings.json` (JSON格式,可读)
- 保存内容: keywords, title_blacklist, shop_blacklist, sort_index, max_items, max_pages, delay_ms
- 启动时 `_build_ui()` 末尾自动调 `_load_settings()` 加载
- `closeEvent` 里自动调 `_save_settings()` 保存
- 新增蓝色"保存设置"按钮,手动保存弹提示
- 备份: gui_main.py.bak-save-settings-20260720

## 验证采集真实性方法
1. 看 `导出数据管理/模拟版-爆款采集/全部数据/baokuan_*.csv` 文件是否存在且有数据
2. CSV行数和日志里"全部N行/符合N行"是否一致
3. CSV里的链接和日志`[采集] 1./2./3.`编号是否对应
4. 标题黑名单生效看日志 `[屏蔽-标题黑名单:xxx]`
5. 价格过滤看日志 `[屏蔽-价格N越界200-5000]`
