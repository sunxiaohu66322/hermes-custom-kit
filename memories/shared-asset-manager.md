---
name: shared-asset-manager
description: AssetManager 资产管理系统配置和运维信息
created: 2026-06-08
updated: 2026-06-08
status: active
source: both
tags: [asset-manager, service, ops, nssm, systemd]
decayType: invariant
---

## 概述

AssetManagerWeb — Flask + React 资产管理系统，214条资产，8分类，知识库7个，React+Tailwind 暗色主题。

## 部署

| 环境 | 主机 | 端口 | 管理方式 |
|------|------|------|----------|
| 生产 | 101 (Linux) | 8090 | systemd: `asset-manager.service` |
| 开发 | 103 (Windows) | 8090 | NSSM: `AssetManagerWeb2` |
| Vite | 103 (Windows) | 8100 | NSSM |

## 运维命令

```bash
# 101 生产重启
sudo systemctl restart asset-manager

# 103 开发重启
nssm restart AssetManagerWeb2

# 备份脚本
# 29个备份脚本，通过 backup_to_101.py 管理
```

## 相关服务

- Skills Manager 启动器: 103:8096