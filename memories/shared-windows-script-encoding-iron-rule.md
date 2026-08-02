---
name: shared-windows-script-encoding-iron-rule
description: 写任何Windows脚本(bat/cmd/vbs/ps1)前的编码铁律——中文是反复翻车源,必须ASCII优先或正确编码,否则报800A0408/800A0409/乱码命令
created: 2026-07-17
updated: 2026-07-30
status: active
source: both
tags: [iron-rule, encoding, windows, script, bat, vbs, powershell, prevention, diagnosis]
reincidence:
  - 2026-07-17: 立此铁律
  - 2026-07-20: 墨工(CD)写"升级WT和PowerShell7.bat"又犯——echo/[错误]/[警告] 全中文塞 if 块,主人双击无反应,查 bat 乱码崩于 if 块中文字面量。重写成纯 ASCII 才跑通。教训:chcp 65001 不是免死金牌,铁律第1条"ASCII优先"必须第一步就执行,不要先写中文再想着改。
  - 2026-07-30: CC诊断桌面3个WSL启动bat"双击无反应"。WSL-Codex-Restart.bat / WSL-Restart-Full.bat 均为 UTF-8无BOM + LF行尾 + 含中文,cmd必崩。后者中文进 `if errorlevel 1 (echo [警告])` 块,最高危。修复:转GBK+CRLF,不动逻辑。纯ASCII的 WSL-Codex-Agents.bat 本就合规。新增"诊断既有坏bat"小节。
decayType: invariant
---

# Windows 脚本编码铁律（强制，写脚本前必过）

## 背景
主人 2026-07-17 怒批："老是因为中文导致程序出问题，不是第一天出了，每次都不长记性。"
历史已有三条分散胶囊(vbs-gbk / ps-utf8-scope / cmd-wrapper-gbk)但没上升成强制铁律，导致反复犯。本条为统领铁律，覆盖所有智能体。

## 铁律正文

### 1. ASCII 优先原则（最高优先）
写 Windows 脚本(bat/cmd/vbs/ps1)时，**能用纯 ASCII 就用纯 ASCII**。
- echo/提示/变量名/注释：一律英文或 ASCII
- 必须用中文时（如 lnk 文件名是中文），**不要在脚本里写中文字面量**，改用 Unicode 码点动态拼：
  - PowerShell: `([char]0x6A21+[char]0x578B+[char]0x76D1+[char]0x63A7)` 拼"模型监控"
  - 这样脚本本身纯 ASCII，任何控制台编码都安全

### 2. 不得已含中文字面量时的编码矩阵
| 脚本类型 | 必须的编码 | 原因 |
|---|---|---|
| `.bat`/`.cmd` | **GBK(ANSI 936)** 或纯 ASCII | cmd.exe 按系统 ANSI 解码，UTF-8 中文 echo 必崩成乱码命令(如 `'t' is not recognized`) |
| `.vbs` | **GBK** | VBS 引擎只认 GBK，UTF-8 报 800A0409(无效字符) |
| `.ps1` (PS 5.x) | **UTF-8 with BOM** | 无 BOM 时 PS 5.x 按 GBK 解析，中文字符串被错码 |
| `.ps1` (PS 7) | UTF-8(可无 BOM) | PS 7 默认 UTF-8，但加 BOM 更稳 |

### 3. Write 工具的坑
Claude Code 的 Write 工具默认存 **UTF-8 无 BOM**。
- 写含中文的 bat/vbs → 必崩
- 救济：写完后用 Python 转码：
  `p=r'路径'; open(p,'w',encoding='gbk').write(open(p,encoding='utf-8').read())`
- 最佳实践：**让脚本纯 ASCII**，从源头避免转码这一步

### 4. 路径铁律（顺带，避免再建错位置）
- 主人桌面 = `G:\Users\Administrator\Desktop`（不是 C 盘！不是 F 盘！）
- `[Environment]::GetFolderPath('Desktop')` 可能返回 C 盘(OneDrive 重定向)，**不可信**
- 建 lnk/写桌面文件：**硬编码 G 盘路径**，别用 GetFolderPath
- AppData 在 F 盘，用户主目录 F 盘

## 写脚本前必过的 checklist
1. 这脚本含中文吗？能换 ASCII 吗？（能→换，到此为止）
2. 含中文且不可避 → 选对编码(bat/vbs=GBK, ps1=UTF-8 BOM)
3. 写完用 Python 验证编码或转码
4. 涉及桌面路径 → 硬编码 G 盘，别用 API 取
5. 含 `chcp 65001` 的 bat 仍可能乱码 → chcp 不是万能，优先回到 ASCII

## 诊断既有坏 bat（"双击无反应/闪退"排查）
写前能防，但既有脚本坏了怎么快速判定是不是编码病？表象和逻辑 bug 一样（无反应/闪退），根因不同。
1. **先 hex 看头,别先读内容找逻辑**：`head -c 60 file.bat | xxd`
2. 判定信号（同时命中=编码崩，不是逻辑问题）：
   - 中文是 UTF-8 内码（`e9`/`e5`/`e8` 开头的三字节序列），不是 GBK（`d6`/`c0` 等双字节）
   - 行尾是裸 `0a`（LF），没有 `0d0a`（CRLF）——cmd 对 LF 在 `()` 块里解析会错位
   - 文件含中文且无 BOM
3. **最高危组合**：中文进了 `if (...)` / `for (...)` 块（如 `if errorlevel 1 ( echo [警告] ... )`）—— cmd 块解析对编码和行尾双重敏感，必崩。
4. 修复（最小改动，不动逻辑）：UTF-8 LF → GBK CRLF
   ```python
   p = "path.bat"
   txt = open(p, encoding="utf-8").read().replace("\r\n","\n").replace("\n","\r\n")
   open(p, "w", encoding="gbk", newline="").write(txt)
   ```
5. 回读校验：`open(p,"rb").read().decode("gbk")` 能还原中文 + `raw.count(b"\r\n")` 等于行数即成功。
6. 纯 ASCII + CRLF 的 bat 不用动（如本案例的 WSL-Codex-Agents.bat）。
7. 修完无法在 WSL 内双击验证，需主人在 Windows 实测。

## 关联
- [[tr-vbs-gbk-encoding]] VBS 必须 GBK
- [[cc-powershell-utf8-and-scope-pitfalls]] PS 无 BOM 坑
- [[cc-desktop-path-on-g-drive]] 桌面在 G 盘
