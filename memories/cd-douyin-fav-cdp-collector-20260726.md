---
name: cd-douyin-fav-cdp-collector-20260726
description: 抖音收藏夹采集改版:CDP连接主人Chrome方案+滑块验证码调研结论
created: 2026-07-26
updated: 2026-07-26
status: active
source: codex
tags: [douyin, cdp, captcha, guangdun, rpa, favorite-collect]
decayType: derived
---

## 背景
光盾RPA 03号(轻版)和04号(重版)抖音收藏夹采集脚本旧版用纯API+abogus签名,2026-07-25失效。
主人要求:模拟自然人操作打开网页采集视频链接,转发豆包,豆包拿不到自动下载+STT。
主人提供新cookie(JSON格式,含sessionid=cc2ed06e43c385983a478e5816452ae8)。

## 核心方案: CDP连接主人Chrome
- 主人Chrome已开CDP 9222端口(cmd.exe /c "netstat -ano | findstr 9222" 可验证)
- Playwright connect_over_cdp("http://127.0.0.1:9222") 连接已登录Chrome
- Chrome已有抖音登录态,直接导航到收藏夹页面无验证码
- 验证结果:提取到26个视频链接(aweme_id+标题),用户CAIDAY KESHY商贸家具专卖店
- 003/04脚本改为CDP优先+备用persistent_context模式

## 关键发现: 验证码触发条件
1. Playwright启动新Chromium + 编程注入cookie -> 抖音检测到自动化 -> 弹"验证码中间页"
2. CDP连接主人Chrome(已登录态) -> 无验证码
3. 结论:不启动新浏览器,用CDP连主人的就行

## 滑块验证码开源项目调研(2026-07-26)
GitHub搜索"douyin slider captcha""tiktok slider captcha""bytedance captcha"结果:

### 1. Gisnsl/tiktok-captcha-solver (19 stars, 2025-12更新)
- 完整API流程:获取验证码->OpenCV求解->模拟轨迹->提交验证
- PuzzleSolver类: Sobel边缘检测+TM_CCOEFF_NORMED模板匹配
- 人性化轨迹: 50-100步,progress线性+随机y偏移
- 依赖TikSign库(x-argus/x-ladon签名) -> 国际版APP专用,国内版不适用
- 代码在: G:\tmp\codex-scratch\captcha_research\gisnsl_solver.py

### 2. xtekky/TikTok-Captcha-Solver (157 stars, 2023-12更新)
- 同Gisnsl方案,纯requests+OpenCV
- 国际版APP API(verification-va.tiktokv.com),国内版不适用
- 代码在: G:\tmp\codex-scratch\captcha_research\xtekky_solver.py

### 3. EveryThingSample/detect-exact-size-match (0 stars, 2025-11更新)
- **专做抖音国内版滑块**(p9-catpcha.byteimg.com CDN)
- peel_gray_border: 多层灰边剥离
- darken_template: 模板暗化(0.55因子)
- fast_match_rgb_with_alpha: RGB三通道加权融合匹配
- 只做图像识别(算X坐标),不含获取/提交流程
- 代码在: G:\tmp\codex-scratch\captcha_research\everythingsample_detect.py

### 4. onurkun/puzzle-captcha-resolver (29 stars)
- 文档不全,未深入

## 结论: 滑块验证码暂搁置
- CDP方案不需要过滑块(主人Chrome已登录)
- 如果将来需要过滑块: EveryThingSample图像匹配 + Gisnsl轨迹生成 + 适配抖音国内版API
- 抖音国内版验证码API端点未知(iframe src: lf-rc1.yhgfb-cn-static.com/obj/rc-verifycenter/rmc-nocaptcha/)
- 需要抓包分析验证码获取/提交的HTTP请求

## 003轻版脚本改动(H:\光盾项目\抖音收藏夹采集_轻版\脚本\)
- start_browser: CDP优先(connect_over_cdp 9222) + 备用(launch_persistent_context)
- goto_favorites: CDP模式直接导航,备用模式注入cookie后导航
- collect_folder_videos: a[href*="/video/"] 提取视频链接
- ask_doubao: 复用 doubao_local_client(D:\SimonApp\douyin-downloader\)
- cookie JSON: cookie/douyin_cookies.json(30条,主人提供)

## 004重版脚本改动(H:\光盾项目\抖音收藏夹采集_重版\脚本\)
- 同003 CDP模式
- 增加: 下载视频(douyin_cli_pipeline) + STT(9977端口) + 生成报告
