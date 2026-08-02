# Force stop the existing instance
Write-Output "=== Stopping existing Web UI (PID 40844) ==="
node "E:\NodePackages\node_modules\hermes-web-ui\bin\hermes-web-ui.mjs" stop 2>&1
Start-Sleep -Seconds 2

# Also kill by PID if still alive
$proc = Get-Process -Id 40844 -ErrorAction SilentlyContinue
if ($proc) {
    Write-Output "Force killing PID 40844"
    Stop-Process -Id 40844 -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
}

# Check all node processes to find any holding 8648
Write-Output "=== Checking for processes on port 8648 ==="
$conns = Get-NetTCPConnection -LocalPort 8648 -ErrorAction SilentlyContinue
if ($conns) {
    foreach ($c in $conns) {
        Write-Output "Killing PID $($c.OwningProcess) on port 8648"
        Stop-Process -Id $c.OwningProcess -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Seconds 2
}

# Remove stale PID/lock files
Write-Output "=== Cleaning lock files ==="
$lockFiles = @(
    "H:\Stable-Archive\.hermes-web-ui\.hwui.pid",
    "H:\Stable-Archive\.hermes-web-ui\hermes-web-ui.pid",
    "H:\Stable-Archive\.hermes-web-ui\server.pid"
)
foreach ($f in $lockFiles) {
    if (Test-Path $f) {
        Write-Output "Removing lock file: $f"
        Remove-Item $f -Force -ErrorAction SilentlyContinue
    }
}

# List all pid-like files
Write-Output "=== Files in data dir ==="
Get-ChildItem "H:\Stable-Archive\.hermes-web-ui" -Filter "*.pid" -ErrorAction SilentlyContinue | ForEach-Object { Write-Output "  PID file: $($_.Name) = $((Get-Content $_.FullName -ErrorAction SilentlyContinue))" }
Get-ChildItem "H:\Stable-Archive\.hermes-web-ui" -Filter "*lock*" -ErrorAction SilentlyContinue | ForEach-Object { Write-Output "  Lock file: $($_.Name)" }

Write-Output "=== Done cleanup ==="
