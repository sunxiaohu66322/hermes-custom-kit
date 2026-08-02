' 创建 Simon 账户启动 Codex Desktop 的快捷方式
Set sh = CreateObject("WScript.Shell")

Set sc = sh.CreateShortcut(sh.SpecialFolders("Desktop") & "\Codex Desktop (Simon).lnk")
sc.TargetPath = "C:\Program Files\WindowsApps\OpenAI.Codex_26.609.9530.0_x64__2p2nqsd0c76g0\app\Codex.exe"
sc.IconLocation = "C:\Program Files\WindowsApps\OpenAI.Codex_26.609.9530.0_x64__2p2nqsd0c76g0\app\Codex.exe,0"
sc.WorkingDirectory = "I:\"
sc.Description = "以当前用户启动 Codex Desktop (如果当前是 Simon 就不弹 WSL 沙箱弹窗)"
sc.Save

WScript.Echo "已创建: " & sh.SpecialFolders("Desktop") & "\Codex Desktop (Simon).lnk"
