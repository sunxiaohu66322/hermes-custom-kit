---
name: cd-hermes-v019-upgrade-config-unify
description: Hermes v0.18.2→v0.19.0升级+terminal/MCP/lock配置统一修复不稳定性根因
created: 2026-07-24
updated: 2026-07-24
status: active
source: codex
tags: [hermes, upgrade, v0.19.0, terminal-config, mcp-cleanup, kanban-lock, config-unify]
decayType: derived
---

## Hermes升级+配置统一(2026-07-24)

触发:主人问"要不要用Codex替换Hermes",调查发现Hermes是NousResearch开源项目(21.9万星MIT),之前误判为闭源。实际不稳定性根因=版本旧(v0.18.2落后2245commits)+配置碎片化。

判断:
1.Hermes本体是github.com/NousResearch/hermes-agent,MIT开源,21.9万星,不换
2.不稳定6个根因:Gateway双实例冲突(代码bug,v0.19已修)、config.yaml语法错误(人为)、F/I盘session路径漂移(环境)、terminal shell=powershell+cwd=/home/simon矛盾(配置)、MCP僵尸(配置)、kanban worker崩溃(继承配置矛盾)
3.其中4个是配置问题,2个是代码bug(v0.19.0已修)

行动:
1.git checkout到origin/main(fea838c9,v0.19.0+7月23日补丁),新venv+uv安装依赖,修复shebang
2.config.yaml terminal: shell powershell→bash, cwd /home/simon→/home/simon/.hermes, auto_source_bashrc true→false
3.清理6个僵尸MCP(tavily/duckduckgo/hermes-studio×3/vision-mcp),保留3个(playwright/context7/netlify)
4.清理8个kanban board lock(renamed .old),dispatcher.lock需重启Gateway释放
5.course-correct exceeded→block fix在plugins/目录(不在hermes-agent/),升级未覆盖,确认仍在
6.codex-dashboard.service从systemd清除(failed状态,文件已不存在)

避坑:
1.Hermes是git clone安装非pip,升级=git checkout上游+重建venv,不是hermes update
2.旧venv是Windows创建的(.pyd文件),WSL里删不掉,需创建新venv目录(venv-new)再改名
3.venv改名后bin/脚本shebang还指向venv-new路径,需sed批量替换
4.本地git是shallow clone+自己的commit,和上游unrelated histories,git merge不行,只能checkout
5.主人的自定义文件(plugins/skills/config/memories/luban/mogong)都在/home/simon/.hermes/根目录,不在hermes-agent/子目录,升级hermes-agent/代码不影响自定义文件
6.terminal shell=powershell+cwd=WSL路径是所有cd bug的根因,Hermes在Windows跑但cwd指WSL=100%崩

详情->: 本对话归档 shared-session-archive.md 2026-07-24 codex条目
