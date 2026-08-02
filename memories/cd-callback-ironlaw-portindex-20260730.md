---
decayType: derived
---

## 更新 (21:50)

### 哨兵重启成功
- 发现哨兵跑在101服务器(PID 1907741, 从7/26运行), 不是WSL本地
- 103上改的代码已scp到101并重启(PID 3434482)
- 代码修复全部生效: Bug1(obsidian_archive)、Bug2(basename误匹配)、Bug3(9125漏扫)

### inventory同步
- 101上inventory只有82个项目(旧版), 103上有97个(新版)
- 8个核心服务端口注册(8088/9123/8791/8096/8090/18801/8648/6806)
- inventory已从103同步到101

### 最终验证结果
| 端口 | 项目名 | found | obsidian |
|------|--------|-------|----------|
| 8088 | Codex Dashboard(回调服务) | True | None |
| 9123 | Sentinel Hub v2(哨兵二号) | True | None |
| 8791 | Memory Hub(记忆管家) | True | None |
| 8096 | 技能管理器桌面版 | True | ✅有值 |
| 8090 | 资产管理 | True | ✅有值 |
| 18801 | Port Manager(端口管理器) | True | None |
| 9125 | (服务未启动) | False | - |
