Write-Output "=== Process 42164 check ==="
$proc = Get-Process -Id 42164 -ErrorAction SilentlyContinue
if ($proc) {
    Write-Output "ALIVE: $($proc.ProcessName), StartTime=$($proc.StartTime)"
} else {
    Write-Output "DEAD: PID 42164 does not exist"
}

Write-Output "`n=== All node.exe with start time ==="
Get-Process node -ErrorAction SilentlyContinue | Select-Object Id, StartTime | Sort-Object StartTime -Descending | Format-Table

Write-Output "=== Port 8648 detailed ==="
Get-NetTCPConnection -LocalPort 8648 -State Listen -ErrorAction SilentlyContinue | Format-List
Get-NetTCPConnection -LocalPort 8648 -ErrorAction SilentlyContinue | Format-Table LocalAddress, LocalPort, State, OwningProcess

Write-Output "=== Port 8642 ==="
Get-NetTCPConnection -LocalPort 8642 -ErrorAction SilentlyContinue | Format-Table LocalAddress, LocalPort, State, OwningProcess

Write-Output "=== Test HTTP ==="
try {
    $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8648/' -UseBasicParsing -TimeoutSec 5
    Write-Output "HTTP $($r.StatusCode) - Content length: $($r.Content.Length)"
} catch {
    Write-Output "HTTP Error: $($_.Exception.Message)"
}
