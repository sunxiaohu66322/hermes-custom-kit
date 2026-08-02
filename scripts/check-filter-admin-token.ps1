# Auto-check: FilterAdministratorToken must be 1
$keyPath = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System'
$valueName = 'FilterAdministratorToken'
$logFile = 'I:\.hermes\logs\filter-admin-token-check.log'
$logDir = Split-Path $logFile
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir -Force | Out-Null }
$ts = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
$current = Get-ItemProperty -Path $keyPath -Name $valueName -ErrorAction SilentlyContinue | Select-Object -ExpandProperty $valueName -ErrorAction SilentlyContinue
if ($current -ne 1) {
    New-ItemProperty -Path $keyPath -Name $valueName -Value 1 -PropertyType DWORD -Force | Out-Null
    "$ts [FIXED] FilterAdministratorToken was $current, set to 1" | Out-File -Append -FilePath $logFile -Encoding utf8
} else {
    "$ts [OK] FilterAdministratorToken = 1" | Out-File -Append -FilePath $logFile -Encoding utf8
}
