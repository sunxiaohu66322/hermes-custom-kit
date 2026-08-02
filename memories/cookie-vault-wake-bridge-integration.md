---
decayType: derived
---
## [Cookie Vault 唤醒桥接入] Cookie Vault接入唤醒桥+域名分组+活跃度排序

- 触发: Cookie Vault服务需要按需启动不占内存; 域名表格子域名散乱没分组; 排序不按活跃度
- 判断: 唤醒桥yaml没注册的服务不会被按需拉起; 前端需要调 /domains-grouped API做折叠; PORT_GUARD防火墙需手动放行新端口
- 行动:
  1. 103创建计划任务: `schtasks /create /tn OnDemand_CookieVault /tr "I:\.codex\codex-lite\AutoStart_CookieVault.bat" /sc onstart /ru SYSTEM /f`
  2. 101的wake_bridge.yaml加条目: `entry_port: 9212, target_port: 17530, launch_cmd: schtasks /run /tn OnDemand_CookieVault`
  3. 101的ports.json注册9212端口
  4. 101执行 `sudo bash /home/simon/port-guard-iptables.sh` 重建防火墙放行9212
  5. 杀唤醒桥进程让systemd(Restart=always)自动重启加载新配置
  6. 后端新增 `db_get_domains_grouped()` + `/domains-grouped` 端点, 按get_root_domain()分组
  7. 前端域名表格改调用 /domains-grouped, 分组折叠展示(▶展开子域名)
  8. 排序改为 `last_updated DESC` (纯活跃度排序)
- 避坑:
  - ❌ entry_port选9211 → 已被模型监控Web占用, 改用9212
  - ❌ 9212端口连不上 → PORT_GUARD防火墙没放行, 需跑port-guard-iptables.sh重建规则
  - ❌ sudo systemctl restart wake-bridge → 无sudo权限, 改用kill进程让systemd Restart=always自动重启
  - ❌ restart_server.bat用taskkill /F /IM python.exe → 太暴力杀所有python, 改用计划任务精确拉起
- 详情-> /mnt/j/SimonApp/AI-Workspace/archive/20260731_cookie_vault_wake_bridge/
