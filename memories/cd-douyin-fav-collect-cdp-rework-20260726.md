---
decayType: derived
---

## 最终验证结果(2026-07-26 01:56)

### 003轻版 E2E验证通过
- CDP连接Chrome(9222) -> 已登录抖音收藏夹页面
- 滚动加载 -> 26个视频链接
- JSONL + Obsidian索引md 生成成功
- 产出路径: H:\光盾项目\抖音收藏夹采集_轻版\采集结果\

### 豆包subprocess模式
- doubao_local_client 用 Playwright Sync API,不能在 asyncio 环境直接调
- 解决: 改用 subprocess 调 ask_doubao_v3.py(独立进程)
- 豆包失败时标记 needs_download,留给04重版处理

### 滑块验证码调研结论
- GitHub开源项目: Gisnsl/tiktok-captcha-solver(19star), xtekky/TikTok-Captcha-Solver(157star), EveryThingSample/detect-exact-size-match(抖音国内版专用)
- 国际版方案(Gisnsl/xtekky)依赖TikSign签名,不适用抖音国内版Web
- EveryThingSample只做图像匹配(OpenCV模板匹配),不含完整获取/提交流程
- **最终结论: 不需要滑块求解器** — CDP模式连接已登录Chrome不触发验证码
- 滑块项目代码已保存到 G:\tmp\codex-scratch\captcha_research\ 备查
