Add-Type @"
using System;
using System.Runtime.InteropServices;
using System.Text;

public class WinAPI {
    [DllImport("user32.dll", SetLastError = true)]
    public static extern IntPtr FindWindow(string lpClassName, string lpWindowName);
    
    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool PostMessage(IntPtr hWnd, uint Msg, IntPtr wParam, IntPtr lParam);
    
    [DllImport("user32.dll", CharSet = CharSet.Auto, SetLastError = true)]
    public static extern int GetWindowText(IntPtr hWnd, StringBuilder lpString, int nMaxCount);
    
    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool EnumWindows(EnumWindowsProc lpEnumFunc, IntPtr lParam);
    
    public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);
    
    public const uint WM_CLOSE = 0x0010;
}
"@

$logFile = "I:\.hermes\logs\dismiss-sandbox-dialog.log"
$logDir = Split-Path $logFile
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir -Force | Out-Null }

while ($true) {
    Start-Sleep -Seconds 3
    
    [WinAPI]::EnumWindows({
        param($hWnd, $lParam)
        $sb = New-Object System.Text.StringBuilder 512
        [WinAPI]::GetWindowText($hWnd, $sb, 512) | Out-Null
        $title = $sb.ToString()
        
        if ($title -match 'codex-windows-sandbox-setup' -or $title -match 'sandbox-setup') {
            [WinAPI]::PostMessage($hWnd, [WinAPI]::WM_CLOSE, [IntPtr]::Zero, [IntPtr]::Zero) | Out-Null
            $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
            "$ts [DISMISSED] $title" | Out-File -Append -FilePath $logFile -Encoding utf8
        }
        return $true
    }, [IntPtr]::Zero) | Out-Null
}
