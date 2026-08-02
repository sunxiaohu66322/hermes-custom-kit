import ctypes

exe = r'D:\Users\Administrator\AppData\Local\Programs\Codex++\codex-plus-plus.exe'

# Try with error checking
handle = ctypes.windll.kernel32.BeginUpdateResourceW(exe, False)
print(f'Handle: {handle}')
print(f'GetLastError after Begin: {ctypes.GetLastError()}')

if handle:
    # Read the manifest via pefile
    import pefile
    pe = pefile.PE(exe)
    for entry in pe.DIRECTORY_ENTRY_RESOURCE.entries:
        if entry.id == 24:
            for res_entry in entry.directory.entries:
                for e in res_entry.directory.entries:
                    data = pe.get_data(e.data.struct.OffsetToData, e.data.struct.Size)
    pe.close()
    
    new_text = data.decode('utf-8').replace('requireAdministrator', 'asInvoker')
    new_bytes = new_text.encode('utf-8')
    
    result = ctypes.windll.kernel32.UpdateResourceW(
        handle, ctypes.c_void_p(24), ctypes.c_void_p(1), 0x0409, new_bytes, len(new_bytes)
    )
    err = ctypes.GetLastError()
    print(f'UpdateResourceW: {result}, GetLastError: {err}')
    
    if result == 0:
        # Format the error message
        import ctypes.wintypes
        buf = ctypes.create_unicode_buffer(256)
        ctypes.windll.kernel32.FormatMessageW(0x1000, None, err, 0, buf, 256, None)
        print(f'Error message: {buf.value}')
    
    ctypes.windll.kernel32.EndUpdateResourceW(handle, True)  # TRUE = discard changes
