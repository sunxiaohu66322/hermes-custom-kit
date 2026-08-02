# Check what's listening on 8648 now
Write-Output "=== Current 8648 process ==="
$conn = Get-NetTCPConnection -LocalPort 8648 -ErrorAction SilentlyContinue
if ($conn) {
    $pidNum = $conn[0].OwningProcess
    $proc = Get-Process -Id $pidNum -ErrorAction SilentlyContinue
    Write-Output "Port 8648 PID: $pidNum"
    if ($proc) {
        Write-Output "Process: $($proc.ProcessName), StartTime: $($proc.StartTime), Path: $($proc.Path)"
    }
}

# Check the server.pid file
$pidFile = "H:\Stable-Archive\.hermes-web-ui\server.pid"
if (Test-Path $pidFile) {
    $pidContent = Get-Content $pidFile
    Write-Output "`nserver.pid content: $pidContent"
}

# Check all server.log files across possible locations
Write-Output "`n=== Looking for active logs ==="
$logLocations = @(
    "H:\Stable-Archive\.hermes-web-ui\logs\server.log",
    "H:\Stable-Archive\.hermes-web-ui\server.log",
    "C:\Users\Administrator\.hermes-web-ui\logs\server.log"
)
foreach ($log in $logLocations) {
    if (Test-Path $log) {
        $info = Get-Item $log
        Write-Output "$log - LastWrite: $($info.LastWriteTime), Size: $($info.Length)"
    }
}
