---
name: shared-network-download-env
description: 103网络与下载环境速查——Clash代理/迅雷/WSL网络隔离/下载工具选择
created: 2026-08-01
updated: 2026-08-01
status: active
source: codex
tags: [network, download, clash, thunder, wsl, iron-rule]
decayType: invariant
---

## 网络环境

- **Clash 代理 (mihomo)**: Windows 端 `127.0.0.1:7890`，只绑 127.0.0.1
- **WSL2 隔离**: WSL 的 127.0.0.1 是 WSL 自己，不是 Windows。WSL 无法通过 `172.30.192.1:7890` 访问 mihomo
- **GitHub 直连**: WSL 直连 GitHub 443 超时（GFW），必须走代理或迅雷
- **pypi 直连**: WSL 直连 pypi.org 超时，需走代理或国内镜像

## 下载工具选择（按文件大小）

| 场景 | 工具 | 命令 |
|------|------|------|
| 大文件 (>50MB) | **迅雷** | `python3 /mnt/i/.hermes/scripts/thunder_download.py <URL>` |
| 小文件 + GitHub | **Windows curl.exe** | `curl.exe -x http://127.0.0.1:7890 -L -o G:\tmp\codex-scratch\<file> <URL>` |
| pip 包 | **下载 wheel 再装** | `curl.exe -x http://127.0.0.1:7890 -L -o G:\tmp\codex-scratch\<pkg>.whl <URL>` → `pip3 install --user <path>.whl` |
| 国内源 | curl/wget 直连 | pip: `-i https://pypi.tuna.tsinghua.edu.cn/simple` |

## 迅雷

- 脚本: `/mnt/i/.hermes/scripts/thunder_download.py`
- 下载目录: `D:\AV\` (WSL: `/mnt/d/AV/`)
- Thunder.exe 路径: `E:\Program Files (x86)\[Windows] 迅雷v11.1.12.1692...\Thunder.exe`
- 迅雷11 移除了 COM 接口，无法脚本化文件名/路径，需 GUI 确认
- 主人可能已手动启动迅雷 GUI，调用脚本传 URL 即可

## Windows curl.exe 下载

- Windows curl.exe 可走 `127.0.0.1:7890` 代理
- **必须用 Windows 路径写文件** (如 `G:\tmp\codex-scratch\`)，不能用 WSL 路径
- 下载后从 WSL 端 `/mnt/g/tmp/codex-scratch/` 访问

## 避坑

1. ❌ WSL 直连 GitHub → 超时
2. ❌ WSL pip 直连 pypi → 超时
3. ❌ 迅雷 URL 传错 → 下 9 字节的 "Not Found"
4. ❌ Windows curl.exe 写 WSL 路径 → Permission denied
5. ✅ 大文件用迅雷 → D:\AV\ → /mnt/d/AV/ 取
6. ✅ 小文件用 curl.exe + 代理 → G:\tmp\ → /mnt/g/tmp/ 取

详情→: thunder_download.py, cd-local-models-setup.md, shared-wsl2-localhost-trap.md
