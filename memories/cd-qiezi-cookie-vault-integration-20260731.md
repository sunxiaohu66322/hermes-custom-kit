---
name: cd-qiezi-cookie-vault-integration-20260731
description: 茄子采集器对接Cookie Vault(17530),自动注入淘宝cookie,cookie过期弹提醒
created: 2026-07-31
updated: 2026-07-31
status: active
source: codex
tags: [qiezi, cookie-vault, integration, taobao, cookie-injection]
decayType: derived
---

# 茄子采集器 + Cookie Vault 对接

## 完成事项
1. Cookie Vault服务端(17530)绑定从127.0.0.1改0.0.0.0,WSL可直连
2. browser_controller.py加CookieVaultClient类(鲁班完成)
3. gui_main.py加Cookie状态栏+过期弹窗+从Vault刷新按钮(墨工完成)
4. smoke3测试通过: "Cookie Vault注入成功,已登录态,无需扫码" + 采集到淘宝链接

## 关键技术点
1. CookieVaultClient用stdlib urllib,不引入新依赖
2. cookie注入: context.add_cookies()格式转换(Vault→Playwright)
3. _m_h5_tk不是登录cookie,是访问淘宝页面时动态生成的,注入登录态cookie后访问首页自动刷新
4. check_cookie_status()非阻塞检查,GUI每30秒轮询
5. needs_login判断: Vault无_m_h5_tk且Chrome不在线→弹窗提醒
6. Cookie Vault服务端绑定0.0.0.0后,WSL用192.168.0.103:17530直连

## 文件改动
- I:\simonapp\qiezi_tab3_extract\lib\browser_controller.py (+CookieVaultClient类, +_inject_vault_cookies, +check_cookie_status, +refresh_from_vault, 改_launch_impl, 改is_logged_in)
- I:\simonapp\qiezi_tab3_extract\gui_main.py (+Cookie状态栏, +_check_cookie定时检查, +_on_refresh_vault按钮, +过期弹窗提醒)
- J:\SimonApp\AI-Workspace\active\20260730_cookie_auto_export\src\server\cookie_server.py (绑定改0.0.0.0)
- 备份: browser_controller.py.bak_v6_cookievault, gui_main.py.bak_v7_cookievault

## Cookie Vault API
- GET http://192.168.0.103:17530/health → 健康检查
- GET http://192.168.0.103:17530/cookies?domain=taobao.com&format=json → cookie列表
- GET http://192.168.0.103:17530/cookies?domain=taobao.com&format=header → cookie header字符串
- GET http://192.168.0.103:17530/scan-domain?domain=taobao.com → 含last_updated的完整行

## 鲁班派单经验
- claude -p "任务" --max-turns 100 可用,但300秒timeout不够大任务
- 鲁班session文件在 ~/.claude/projects/<project-dir-hash>/<session-id>.jsonl
- 鲁班完成browser_controller.py改动约4分钟(含读文件+改+验证import)
- gui_main.py的UI改动墨工自己做更快(鲁班派单链路不稳定)

## 验收结果
- smoke3.py输出: "Cookie Vault 注入成功，已登录态，无需扫码"
- 采集到item.taobao.com链接(非0条)
- 不再出现 "cookie 中未找到 _m_h5_tk" 警告
- check_cookie_status()返回: vault_alive=True, needs_login=False, message="已注入Cookie,等待Chrome就绪"
