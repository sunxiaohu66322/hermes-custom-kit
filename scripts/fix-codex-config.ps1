# fix-codex-config.ps1
# Codex Desktop 更新后自动修复 config.toml
# 用法: powershell -ExecutionPolicy Bypass -File I:\.hermes\scripts\fix-codex-config.ps1

$path = "C:\Users\Administrator\.codex\config.toml"

if (-not (Test-Path $path)) {
    Write-Host "ERROR: config.toml not found at $path" -ForegroundColor Red
    exit 1
}

# Remove ReadOnly if set
Set-ItemProperty $path -Name IsReadOnly -Value $false

$content = [System.IO.File]::ReadAllText($path)
$original = $content
$changes = @()

# Fix 1: sandbox_mode must be danger-full-access (NOT unelevated)
if ($content -match 'sandbox_mode\s*=\s*"unelevated"') {
    $content = $content -replace 'sandbox_mode\s*=\s*"unelevated"', 'sandbox_mode = "danger-full-access"'
    $changes += "sandbox_mode: unelevated -> danger-full-access"
}

# Fix 2: windows.sandbox must be unelevated (NOT danger-full-access)
if ($content -match 'sandbox\s*=\s*"danger-full-access"') {
    # Only fix under [windows] section — the word "sandbox" without "_mode"
    $content = $content -replace '(?<!_mode)\bsandbox\s*=\s*"danger-full-access"', 'sandbox = "unelevated"'
    $changes += "windows.sandbox: danger-full-access -> unelevated"
}

# Fix 3: TOML unicode escape issue with backslash paths
if ($content -match "C:\\\\tmp\\\\uv-cache") {
    $content = $content.Replace("C:\tmp\uv-cache", "C:/tmp/uv-cache")
    $content = $content.Replace("C:\tmp\uv-tools", "C:/tmp/uv-tools")
    $changes += "UV paths: backslash -> forward slash"
}

if ($content -eq $original) {
    Write-Host "OK: config.toml already correct, no changes needed" -ForegroundColor Green
} else {
    [System.IO.File]::WriteAllText($path, $content)
    Write-Host "FIXED: config.toml updated:" -ForegroundColor Yellow
    $changes | ForEach-Object { Write-Host "  - $_" }
}

# Final verification
Write-Host "`n--- Verification ---"
Select-String -Path $path -Pattern 'sandbox' | ForEach-Object { Write-Host $_.Line }
