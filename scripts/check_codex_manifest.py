import shutil
from datetime import datetime

exe = r'D:\Users\Administrator\AppData\Local\Programs\Codex++\codex-plus-plus.exe'
log = r'I:\.hermes\logs\codex-manifest-check.log'

ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
with open(exe, 'rb') as f:
    data = f.read()

if b'requireAdministrator' in data:
    shutil.copy2(exe, exe + '.bak')
    data = data.replace(b'requireAdministrator', b'asInvoker' + b' ' * 12)
    with open(exe, 'wb') as f:
        f.write(data)
    with open(log, 'a', encoding='utf-8') as f:
        f.write(f'{ts} [FIXED] requireAdministrator -> asInvoker\n')
else:
    with open(log, 'a', encoding='utf-8') as f:
        f.write(f'{ts} [OK] manifest is asInvoker\n')
