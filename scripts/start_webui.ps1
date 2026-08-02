# Check if PID 40844 is real
$proc = Get-Process -Id 40844 -ErrorAction SilentlyContinue
if ($proc) {
    Write-Output "PID 40844 is alive: $($proc.ProcessName)"
} else {
    Write-Output "PID 40844 does not exist (stale pid file was the issue)"
}

# Now start the service fresh
Write-Output "=== Starting Web UI service ==="
$env:AUTH_DISABLED = "1"
$env:HERMES_AGENT_BRIDGE_PYTHON = "C:\Python311\python.exe"
$env:HERMES_AGENT_ROOT = "I:\C_Moved\Python311_site-packages"
$env:API_SERVER_ENABLED = "1"
$env:API_SERVER_PORT = "8642"
$env:API_SERVER_HOST = "127.0.0.1"
$env:API_SERVER_KEY = "hermes-local-key-2024"

# Start using Start-Process to run in background
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = "node"
$psi.Arguments = '"E:\NodePackages\node_modules\hermes-web-ui\bin\hermes-web-ui.mjs" start --port 8648'
$psi.UseShellExecute = $false
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.CreateNoWindow = $true
$psi.EnvironmentVariables["AUTH_DISABLED"] = "1"
$psi.EnvironmentVariables["HERMES_AGENT_BRIDGE_PYTHON"] = "C:\Python311\python.exe"
$psi.EnvironmentVariables["HERMES_AGENT_ROOT"] = "I:\C_Moved\Python311_site-packages"
$psi.EnvironmentVariables["API_SERVER_ENABLED"] = "1"
$psi.EnvironmentVariables["API_SERVER_PORT"] = "8642"
$psi.EnvironmentVariables["API_SERVER_HOST"] = "127.0.0.1"
$psi.EnvironmentVariables["API_SERVER_KEY"] = "hermes-local-key-2024"

$p = [System.Diagnostics.Process]::Start($psi)
Write-Output "Started process PID: $($p.Id)"

# Wait for startup and capture output
Start-Sleep -Seconds 8
if (-not $p.HasExited) {
    Write-Output "Process still running after 8s"
} else {
    Write-Output "Process EXITED with code: $($p.ExitCode)"
    Write-Output "=== STDOUT ==="
    $stdout = $p.StandardOutput.ReadToEnd()
    Write-Output $stdout.Substring(0, [Math]::Min(2000, $stdout.Length))
    Write-Output "=== STDERR ==="
    $stderr = $p.StandardError.ReadToEnd()
    Write-Output $stderr.Substring(0, [Math]::Min(2000, $stderr.Length))
}

# Check port
$conn = Get-NetTCPConnection -LocalPort 8648 -ErrorAction SilentlyContinue
if ($conn) {
    Write-Output "SUCCESS: Port 8648 listening (PID: $($conn[0].OwningProcess))"
} else {
    Write-Output "FAILED: Port 8648 not listening"
}
