# Check and fix Codex++ manifest (requireAdministrator -> asInvoker)
$exe = 'D:\Users\Administrator\AppData\Local\Programs\Codex++\codex-plus-plus.exe'
$logFile = 'I:\.hermes\logs\codex-manifest-check.log'
$logDir = Split-Path $logFile
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir -Force | Out-Null }

$ts = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'

# Read manifest from exe using python
$manifest = python -c @"
import pefile
pe = pefile.PE(r'$exe')
for entry in pe.DIRECTORY_ENTRY_RESOURCE.entries:
    if entry.id == 24:
        for res_entry in entry.directory.entries:
            for e in res_entry.directory.entries:
                print(pe.get_data(e.data.struct.OffsetToData, e.data.struct.Size).decode('utf-8'))
pe.close()
`@

if ($manifest -match 'requireAdministrator') {
    # Fix it
    python -c @"
import ctypes
from ctypes import wintypes
import pefile
kernel32 = ctypes.windll.kernel32
exe = r'$exe'
pe = pefile.PE(exe)
for entry in pe.DIRECTORY_ENTRY_RESOURCE.entries:
    if entry.id == 24:
        for res_entry in entry.directory.entries:
            for e in res_entry.directory.entries:
                data = pe.get_data(e.data.struct.OffsetToData, e.data.struct.Size).decode('utf-8')
                new_data = data.replace('requireAdministrator', 'asInvoker')
                new_bytes = new_data.encode('utf-8')
                handle = kernel32.BeginUpdateResourceW(exe, False)
                buf = ctypes.create_string_buffer(new_bytes)
                kernel32.UpdateResourceW(handle, ctypes.cast(24, ctypes.c_wchar_p), ctypes.c_wchar_p('1'), 0x0409, buf, len(new_bytes))
                kernel32.EndUpdateResourceW(handle, False)
                print('FIXED')
pe.close()
`@
    "$ts [FIXED] Codex++ manifest was requireAdministrator, changed to asInvoker" | Out-File -Append -FilePath $logFile -Encoding utf8
} else {
    "$ts [OK] Codex++ manifest is asInvoker" | Out-File -Append -FilePath $logFile -Encoding utf8
}
