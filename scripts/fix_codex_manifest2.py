import ctypes
from ctypes import wintypes
import pefile
import sys

exe = r'D:\Users\Administrator\AppData\Local\Programs\Codex++\codex-plus-plus.exe'

pe = pefile.PE(exe)
manifest_bytes = None
for entry in pe.DIRECTORY_ENTRY_RESOURCE.entries:
    if entry.id == 24:
        for res_entry in entry.directory.entries:
            for e in res_entry.directory.entries:
                rva = e.data.struct.OffsetToData
                size = e.data.struct.Size
                manifest_bytes = pe.get_data(rva, size)
                break
pe.close()

old_text = manifest_bytes.decode('utf-8')
new_text = old_text.replace('requireAdministrator', 'asInvoker')
new_bytes = new_text.encode('utf-8')

print(f'Old size: {len(manifest_bytes)}, New size: {len(new_bytes)}')
print(f'Old has requireAdministrator: {"requireAdministrator" in old_text}')
print(f'New has asInvoker: {"asInvoker" in new_text}')
print(f'New has requireAdministrator: {"requireAdministrator" in new_text}')

# Use Win32 API with proper types
# BeginUpdateResourceW(LPCWSTR pFileName, BOOL bDeleteExistingResources)
begin = ctypes.windll.kernel32.BeginUpdateResourceW
begin.restype = ctypes.c_void_p
handle = begin(exe, False)
print(f'Handle: {handle}')

if handle:
    # UpdateResourceW(handle, lpType, lpName, wLanguage, lpData, cb)
    update = ctypes.windll.kernel32.UpdateResourceW
    update.restype = ctypes.c_long
    
    # RT_MANIFEST = 24, passed as MAKEINTRESOURCE (cast int to pointer)
    rt_manifest = ctypes.cast(24, ctypes.c_void_p)
    name_1 = ctypes.cast(1, ctypes.c_void_p)
    
    result = update(
        ctypes.c_void_p(handle),
        ctypes.c_void_p(rt_manifest),
        ctypes.c_void_p(name_1),
        0x0409,  # MAKELANGID(LANG_NEUTRAL, SUBLANG_NEUTRAL) 
        new_bytes,
        len(new_bytes)
    )
    print(f'UpdateResourceW result: {result}')
    
    end = ctypes.windll.kernel32.EndUpdateResourceW
    end.restype = ctypes.c_long
    commit_result = end(ctypes.c_void_p(handle), False)
    print(f'EndUpdateResourceW result: {commit_result}')
    
    if result != 0:
        # Verify
        pe2 = pefile.PE(exe)
        for entry in pe2.DIRECTORY_ENTRY_RESOURCE.entries:
            if entry.id == 24:
                for res_entry in entry.directory.entries:
                    for e2 in res_entry.directory.entries:
                        verify = pe2.get_data(e2.data.struct.OffsetToData, e2.data.struct.Size).decode('utf-8')
                        if 'asInvoker' in verify:
                            print('VERIFIED: asInvoker found')
                        else:
                            print('VERIFY FAILED')
        pe2.close()
else:
    print(f'BeginUpdateResourceW failed: {ctypes.GetLastError()}')
