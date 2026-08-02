# Hermes Custom Kit — 主人定制资产一键安装包

> 像 Phoenix 不死鸟一样：独立打包、独立安装、Hermes 升级后一键恢复所有定制。

## 快速使用

```bash
# 完整安装（补丁 + 插件 + 配置 + 脚本 + 记忆 + SOUL + WSL适配器）
./install.sh

# 只装插件
./install.sh --plugins-only

# 只打源码补丁
./install.sh --patches-only /path/to/hermes-agent

# 预览不执行
./install.sh --dry-run

# pip安装的Hermes（无源码目录，跳过补丁）
./install.sh --no-patches
```

## 包含什么

| 步骤 | 内容 | 说明 |
|------|------|------|
| Step 1 | 源码补丁 | delegate_tool.py + claude_client.py + codex_client.py |
| Step 2 | 14个自定义插件 | anti-loop, dispatch-guard, phoenix-v7, error-deep-memory 等 |
| Step 3 | 配置参考 | config.yaml.reference（手动对比合并） |
| Step 4 | 152个脚本 | memory/, scrapling/, thunder_download 等 |
| Step 5 | 157条记忆胶囊 | 不覆盖已存在的 |
| Step 6 | SOUL.md | 主人定制身份文件 |
| Step 7 | 6个WSL适配器 | dongfeng1, ccswitch, launch-agents 等 |

## Hermes 升级后恢复流程

1. hermes upgrade（或 pip install --upgrade hermes-agent）
2. cd hermes-custom-kit && ./install.sh
3. 手动对比 config/config.yaml.reference 合并到 ~/.hermes/config.yaml
4. hermes restart
5. hermes phoenix-status 验证

## 目录结构

```
hermes-custom-kit/
├── install.sh              # 一键安装脚本
├── uninstall.sh            # 卸载脚本
├── MANIFEST.txt            # 资产清单
├── patches/                # 源码补丁（文件级覆盖）
│   ├── delegate_tool.py    # 智能路由 + Agent Channel 通知
│   ├── model-providers/
│   │   ├── claude-code/claude_client.py  # 进程池 + 24h保活
│   │   └── mogong/codex_client.py        # Codex 适配
│   └── git-patches/        # git format-patch 格式（备选）
├── plugins/                # 14个自定义插件
├── config/
│   ├── config.yaml.reference  # 配置参考（含所有定制段）
│   ├── SOUL.md
│   └── env.template
├── scripts/                # 152个工具脚本
├── memories/               # 157条记忆胶囊
└── wsl-adapters/           # 6个WSL桥接脚本
```

## 版本

- v1.0.0 — 2026-08-02 首版
- Hermes 基线: v0.19.1
