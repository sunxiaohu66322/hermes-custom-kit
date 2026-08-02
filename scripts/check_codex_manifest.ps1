# Check and fix Codex++ manifest using .NET Interop
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class NativeMethods {
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    public static extern IntPtr BeginUpdateResource(string pFileName, bool bDeleteExistingResources);
    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern bool UpdateResource(IntPtr hUpdate, IntPtr lpType, IntPtr lpName, ushort wLanguage, byte[] lpData, uint cb);
    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern bool EndUpdateResource(IntPtr hUpdate, bool fDiscard);
}
"@

$exe = 'D:\Users\Administrator\AppData\Local\Programs\Codex++\codex-plus-plus.exe'
$logFile = 'I:\.hermes\logs\codex-manifest-check.log'
$logDir = Split-Path $logFile
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir -Force | Out-Null }
$ts = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'

# Read manifest
$manifest = & python -c "
import pefile
pe = pefile.PE(r'D:\Users\Administrator\AppData\Local\Programs\Codex++\codex-plus-plus.exe')
for entry in pe.DIRECTORY_ENTRY_RESOURCE.entries:
    if entry.id == 24:
        for res_entry in entry.directory.entries:
            for e in res_entry.directory.entries:
                print(pe.get_data(e.data.struct.OffsetToData, e.data.struct.Size).decode('utf-8'), end='')
pe.close()
"

if ($manifest -match 'requireAdministrator') {
    $newManifest = $manifest -replace 'requireAdministrator', 'asInvoker'
    $newBytes = [System.Text.Encoding]::UTF8.GetBytes($newManifest)
    
    $handle = [NativeMethods]::BeginUpdateResource($exe, $false)
    if ($handle -ne [IntPtr]::Zero) {
        $result = [NativeMethods]::UpdateResource($handle, [IntPtr]24, [IntPtr]1, 0x0409, $newBytes, [uint32]$newBytes.Length)
        if ($result) {
            [NativeMethods]::EndUpdateResource($handle, $false)
            "$ts [FIXED] requireAdministrator -> asInvoker" | Out-File -Append -FilePath $logFile -Encoding utf8
        } else {
            [NativeMethods]::EndUpdateResource($handle, $true)
            "$ts [ERROR] UpdateResource failed" | Out-File -Append -FilePath $logFile -Encoding utf8
        }
    }
} else {
    "$ts [OK] manifest is asInvoker" | Out-File -Append -FilePath $logFile -Encoding utf8
}
