# Auto-dismiss sandbox banner using UI automation
# This script watches for the sandbox dialog and clicks dismiss

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
using System.Text;

public class WinAPI {
    [DllImport("user32.dll")]
    public static extern IntPtr FindWindow(string lpClassName, string lpWindowName);
    
    [DllImport("user32.dll")]
    public static extern bool SetForegroundWindow(IntPtr hWnd);
    
    [DllImport("user32.dll")]
    public static extern IntPtr FindWindowEx(IntPtr hwndParent, IntPtr hwndChildAfter, string lpszClass, string lpszWindow);
    
    [DllImport("user32.dll", CharSet = CharSet.Auto)]
    public static extern int GetWindowText(IntPtr hWnd, StringBuilder lpString, int nMaxCount);
    
    [DllImport("user32.dll")]
    public static extern bool EnumWindows(EnumWindowsProc lpEnumFunc, IntPtr lParam);
    
    [DllImport("user32.dll")]
    public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint lpdwProcessId);
    
    public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);
}
"@

Write-Host "Watching for sandbox dialog... (Ctrl+C to stop)"
Write-Host "This will auto-dismiss the sandbox banner every 5 seconds"

while ($true) {
    Start-Sleep -Seconds 5
    
    # Find Codex windows
    $codexProcs = Get-Process -Name "Codex" -ErrorAction SilentlyContinue
    if ($codexProcs.Count -eq 0) { continue }
    
    # Try to send Escape key to dismiss any modal
    foreach ($proc in $codexProcs) {
        if ($proc.MainWindowHandle -ne [IntPtr]::Zero) {
            # Use SendKeys to send Escape
            [System.Windows.Forms.SendKeys]::SendWait("{ESC}")
            break
        }
    }
}
