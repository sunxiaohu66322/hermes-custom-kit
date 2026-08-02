---
decayType: derived
---
# cd-clipboard-img-to-path

**tr_id**: 待关联
**写入者**: 墨工(CD)
**日期**: 2026-07-20

## 场景
Codex/Claude Code命令框粘贴图片报"Failed to paste image"。主人要Win+Shift+S截图后Ctrl+V直接粘贴图片路径(非图片本身)。

## 方案
PowerShell轮询监听器(非消息泵):每500ms检查剪切板,ContainsImage()=true时存PNG到G:\tmp\clipboard-images\,把路径回写剪切板。图片指纹(WxH)防重复。

## 核心经验
1. **轮询优于消息泵**: Application.Run()+AddClipboardFormatListener在WSL interop下不稳定(收WM_CLIPBOARDUPDATE后crash);while循环+Start-Sleep+Clipboard.ContainsImage()最可靠,已验证
2. **WSL调pwsh7的坑**: pwsh.exe在/mnt/c无Linux x位(rw-r--r--)→直接exec报Permission denied。解法:Python subprocess调/mnt/c/Windows/System32/cmd.exe(有x位)→cmd内pwsh -File xxx.ps1(路径无空格不带引号)
3. **PS7 Add-Type引用**: 需System.ComponentModel+System.ComponentModel.Primitives(Forms.Timer继承Component),否则CS0012编译错
4. **隐藏启动**: VBS shell.Run(...,0,False) + pwsh -NoProfile,不用-WindowStyle Hidden(VBS的0已隐藏)
5. **优雅退出**: stop.bat写STOP_CLIP空文件,脚本while循环检测到即break(不杀进程)

## 关键路径
- 脚本: G:\SimonApp\tools\clip-img-to-path\clip-img-to-path.ps1
- 启动VBS: start-clip-img.vbs | 安装: install-autostart.bat | 停止: stop.bat | 自测: test-self.bat
- 图片存: G:\tmp\clipboard-images\cb_YYYYMMDD_HHMMSS.png
- 日志: G:\tmp\clipboard-images\clip-img-to-path.log
- 开机自启: HKCU\...\Run\ClipImgToPath = wscript.exe "VBS路径"

## 避坑
- Add-Type在WSL interop启动慢(11秒),Windows原生0秒
- SetText触发WM_CLIPBOARDUPDATE但ContainsImage()返回false→安全
- 同图片被保存两次的bug:$lastSig清空导致→改为$lastSig=$sig保留
