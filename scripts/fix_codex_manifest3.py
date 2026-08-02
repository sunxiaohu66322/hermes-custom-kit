import ctypes
from ctypes import wintypes
import pefile

exe = r'D:\Users\Administrator\AppData\Local\Programs\Codex++\codex-plus-plus.exe'

pe = pefile.PE(exe)
manifest_bytes = None
for entry in pe.DIRECTORY_ENTRY_RESOURCE.entries:
    if entry.id == 24:
        for res_entry in entry.directory.entries:
            for e in res_entry.directory.entries:
                manifest_bytes = pe.get_data(e.data.struct.OffsetToData, e.data.struct.Size)
                break
pe.close()

old_text = manifest_bytes.decode('utf-8')
new_text = old_text.replace('requireAdministrator', 'asInvoker')
new_bytes = new_text.encode('utf-8')

handle = ctypes.windll.kernel32.BeginUpdateResourceW(exe, False)
if handle:
    # MAKEINTRESOURCE(24) = c_void_p(24), MAKEINTRESOURCE(1) = c_void_p(1)
    result = ctypes.windll.kernel32.UpdateResourceW(
        handle, ctypes.c_void_p(24), ctypes.c_void_p(1), 0x0409, new_bytes, len(new_bytes)
    )
    ctypes.windll.kernel32.EndUpdateResourceW(handle, False)
    print(f'Update result: {result}')
    
    # Verify
    pe2 = pefile.PE(exe)
    for entry in pe2.DIRECTORY_ENTRY_RESOURCE.entries:
        if entry.id == 24:
            for res_entry in entry.directory.entries:
                for e2 in res_entry.directory.entries:
                    v = pe2.get_data(e2.data.struct.OffsetToData, e2.data.struct.Size).decode('utf-8')
                    print('Has asInvoker:', 'asInvoker' in v)
                    print('Has requireAdministrator:', 'requireAdministrator' in v)
    pe2.close()
