# Kill any zombie node processes that might hold port 8648
Write-Output "=== Killing existing Web UI processes ==="
$portProcs = Get-NetTCPConnection -LocalPort 8648 -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique
if ($portProcs) {
    foreach ($p in $portProcs) {
        Write-Output "Killing PID $p holding port 8648"
        Stop-Process -Id $p -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Seconds 2
}

# Clean up tmp files that cause EPERM
Write-Output "=== Cleaning tmp files ==="
Get-ChildItem 'I:\.hermes\config.yaml.tmp.*' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue
Write-Output "Tmp files cleaned"

# Set environment variables and start the service
Write-Output "=== Starting Web UI service ==="
$env:AUTH_DISABLED = "1"
$env:HERMES_AGENT_BRIDGE_PYTHON = "C:\Python311\python.exe"
$env:HERMES_AGENT_ROOT = "I:\C_Moved\Python311_site-packages"
$env:API_SERVER_ENABLED = "1"
$env:API_SERVER_PORT = "8642"
$env:API_SERVER_HOST = "127.0.0.1"
$env:API_SERVER_KEY = "hermes-local-key-2024"

# Start in background using Start-Process
$process = Start-Process -FilePath "node" -ArgumentList '"E:\NodePackages\node_modules\hermes-web-ui\bin\hermes-web-ui.mjs" start --port 8648' -PassThru -WindowStyle Hidden
Write-Output "Started node process PID: $($process.Id)"
Write-Output "Waiting 10 seconds for startup..."
Start-Sleep -Seconds 10

# Verify
Write-Output "=== Verification ==="
$conn = Get-NetTCPConnection -LocalPort 8648 -ErrorAction SilentlyContinue
if ($conn) {
    Write-Output "SUCCESS: Port 8648 is listening (PID: $($conn[0].OwningProcess))"
} else {
    Write-Output "FAILED: Port 8648 is NOT listening"
}
