# wb_bridge.ps1 — WorkBuddy memory bridge to hermes shared memory
# Scans WB local memory -> converts to compliant capsules -> writes to I:\.hermes\memories\
# Usage: powershell -ExecutionPolicy Bypass -File I:\.hermes\scripts\memory\wb_bridge.ps1 [-DryRun]

param([switch]$DryRun)

$ErrorActionPreference = "Stop"
$wbMem = "F:\Users\Administrator\.workbuddy\memory"
$hermesMem = "I:\.hermes\memories"
$indexFile = "$hermesMem\INDEX.md"
$stateFile = "$hermesMem\wb_bridge.state"
$ts = Get-Date -Format "yyyyMMdd_HHmmss"

if (-not (Test-Path $wbMem)) { Write-Host "[WARN] WB memory dir not found: $wbMem"; exit 0 }
if (-not (Test-Path $hermesMem)) { Write-Host "[ERROR] hermes memories not found"; exit 1 }

# Read last sync timestamp
$lastSync = [DateTime]::MinValue
if (Test-Path $stateFile) {
    $lastSyncStr = Get-Content $stateFile -Raw -ErrorAction SilentlyContinue
    if ($lastSyncStr) { [datetime]::TryParse($lastSyncStr.Trim(), [ref]$lastSync) | Out-Null }
}
Write-Host "[$ts] WB Bridge: lastSync=$lastSync DryRun=$DryRun"

# Scan WB memory for files newer than lastSync
$wbFiles = Get-ChildItem $wbMem -Filter "*.md" -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $lastSync }
if (-not $wbFiles -or $wbFiles.Count -eq 0) { Write-Host "No new WB memory files to sync."; exit 0 }

foreach ($f in $wbFiles) {
    $content = Get-Content $f.FullName -Raw -Encoding UTF8
    # Generate capsule filename: wb-<sanitized_name>.md
    $safeName = ($f.BaseName -replace '[^a-zA-Z0-9_-]', '') -replace '^[0-9]*_memory$', 'session'
    if ($safeName.Length -lt 2) { $safeName = "session" }
    $capsuleName = "wb-$safeName.md"
    $capsulePath = "$hermesMem\$capsuleName"

    # Build compliant capsule (must have triggers/actions fields, <=800 bytes body)
    $capsuleBody = "## [WB-$safeName] WB memory bridge capsule`r`n"
    $capsuleBody += "`r`n"
    $capsuleBody += "触发: WB local memory sync (file=$($f.Name))`r`n"
    $capsuleBody += "判断: WB bridge auto-sync from $wbMem`r`n"
    $capsuleBody += "行动: capsule written to hermes memories via wb_bridge.ps1`r`n"
    # Truncate content to fit 800 bytes
    $header = $capsuleBody
    $remaining = 800 - $header.Length
    if ($remaining -gt 0 -and $content.Length -gt 0) {
        $excerpt = $content.Substring(0, [Math]::Min($content.Length, $remaining))
        $capsuleBody = $header + "避坑: " + $excerpt + "`r`n"
    } else {
        $capsuleBody = $header + "避坑: (empty)`r`n"
    }

    if ($DryRun) {
        Write-Host "  [DRY RUN] Would write: $capsulePath ($($capsuleBody.Length) bytes)" -ForegroundColor Yellow
        continue
    }

    # Write capsule
    [System.IO.File]::WriteAllText($capsulePath, $capsuleBody, [System.Text.UTF8Encoding]::new($false))
    Write-Host "  Written: $capsulePath" -ForegroundColor Green

    # Update INDEX.md
    $indexLine = "- [WB-$safeName]($capsuleName) — WB bridge sync ($ts)"
    Add-Content -Path $indexFile -Value $indexLine -Encoding UTF8
    Write-Host "  Indexed: $indexLine" -ForegroundColor Green
}

# Update state file
if (-not $DryRun) {
    (Get-Date).ToString("o") | Set-Content $stateFile -Encoding UTF8
    Write-Host "State updated: $stateFile" -ForegroundColor Cyan
}
Write-Host "WB Bridge sync complete."
