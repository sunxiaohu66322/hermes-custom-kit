#!/usr/bin/env python3
import subprocess
import sys

result = subprocess.run(
    [sys.executable, r"C:\Users\Administrator\AppData\Roaming\DouDianBrowsers\cookie_keeper.py", "check"],
    capture_output=True, text=True, timeout=300
)
print(result.stdout)
if result.stderr:
    print(result.stderr, file=sys.stderr)
sys.exit(result.returncode)
