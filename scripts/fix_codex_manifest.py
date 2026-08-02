import ctypes
from ctypes import wintypes
import pefile

kernel32 = ctypes.windll.kernel32
RT_MANIFEST = 24
exe = r'D:\Users\Administrator\AppData\Local\Programs\Codex++\codex-plus-plus.exe'

pe = pefile.PE(exe)
manifest = None
for entry in pe.DIRECTORY_ENTRY_RESOURCE.entries:
    if entry.id == RT_MANIFEST:
        for res_entry in entry.directory.entries:
            for e in res_entry.directory.entries:
                data = pe.get_data(e.data.struct.OffsetToData, e.data.struct.Size).decode('utf-8')
                manifest = data
                new_data = data.replace('requireAdministrator', 'asInvoker')
                new_bytes = new_data.encode('utf-8')
                
                handle = kernel32.BeginUpdateResourceW(exe, False)
                buf = ctypes.create_string_buffer(new_bytes)
                ok = kernel32.UpdateResourceW(handle, ctypes.cast(RT_MANIFEST, ctypes.c_wchar_p), ctypes.c_wchar_p('1'), 0x0409, buf, len(new_bytes))
                kernel32.EndUpdateResourceW(handle, False)
                print(f'UpdateResourceW returned: {ok}')
pe.close()

# Verify
pe2 = pefile.PE(exe)
for entry in pe2.DIRECTORY_ENTRY_RESOURCE.entries:
    if entry.id == RT_MANIFEST:
        for res_entry in entry.directory.entries:
            for e in res_entry.directory.entries:
                result = pe2.get_data(e.data.struct.OffsetToData, e.data.struct.Size).decode('utf-8')
                if 'asInvoker' in result:
                    print('VERIFIED: asInvoker')
                elif 'requireAdministrator' in result:
                    print('FAILED: still requireAdministrator')
pe2.close()
