Write-Output "=== node.exe processes ==="
Get-Process node -ErrorAction SilentlyContinue | Select-Object Id, StartTime | Format-Table
Write-Output "=== Port 8648 ==="
$conn = Get-NetTCPConnection -LocalPort 8648 -ErrorAction SilentlyContinue
if ($conn) {
    $conn | Select-Object LocalPort, State, OwningProcess | Format-Table
} else {
    Write-Output "Port 8648: NOT LISTENING"
}
Write-Output "=== Port 8642 (upstream API server) ==="
$conn2 = Get-NetTCPConnection -LocalPort 8642 -ErrorAction SilentlyContinue
if ($conn2) {
    $conn2 | Select-Object LocalPort, State, OwningProcess | Format-Table
} else {
    Write-Output "Port 8642: NOT LISTENING"
}
Write-Output "=== Junction check ==="
Get-Item 'C:\Users\Administrator\.hermes-web-ui' -Force | Select-Object Attributes, Target, LinkType | Format-List
Write-Output "=== Disk H: ==="
if (Test-Path 'H:\') { Write-Output "H: drive EXISTS" } else { Write-Output "H: drive MISSING!" }
