# 注册所有 Codex 相关的开机任务
$ErrorActionPreference = 'Stop'
$logFile = 'I:\.hermes\logs\task-registration.log'
$logDir = Split-Path $logFile
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir -Force | Out-Null }

$ts = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'

$tasks = @(
    'Hermes-CheckFilterAdminToken',
    'Hermes-CheckCodexManifest',
    'Hermes-CodexConfigGuardian',
    'Hermes-DismissSandboxDialog'
)

$scripts = @{
    'Hermes-CheckFilterAdminToken' = 'I:\.hermes\scripts\check-filter-admin-token.ps1'
    'Hermes-CheckCodexManifest'    = 'I:\.hermes\scripts\check-codex-manifest.ps1'
    'Hermes-CodexConfigGuardian'   = 'I:\.hermes\scripts\config-guardian.ps1'
    'Hermes-DismissSandboxDialog'  = 'I:\.hermes\scripts\dismiss-sandbox-error.ps1'
}

foreach ($name in $tasks) {
    $script = $scripts[$name]
    schtasks /Delete /TN $name /F 2>&1 | Out-Null
    $tr = "cmd.exe /c powershell.exe -ExecutionPolicy Bypass -WindowStyle Hidden -File '" + $script + "'"
    $out = schtasks /Create /TN $name /TR $tr /SC ONLOGON /RL HIGHEST /RU SYSTEM /F 2>&1
    if ($LASTEXITCODE -eq 0) {
        "$ts [OK] $name" | Out-File -Append -FilePath $logFile -Encoding utf8
        Write-Host "[OK] $name" -ForegroundColor Green
    } else {
        "$ts [FAIL] $name : $out" | Out-File -Append -FilePath $logFile -Encoding utf8
        Write-Host "[FAIL] $name : $out" -ForegroundColor Red
    }
}

Write-Host ''
Write-Host '=== 验证 ===' -ForegroundColor Cyan
schtasks /Query /FO TABLE 2>&1 | Select-String 'Hermes-'
