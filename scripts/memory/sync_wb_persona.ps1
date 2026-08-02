# DEPRECATED: Use sync_wb_persona.py instead (PS5 regex breaks on Chinese)
# sync_wb_persona.ps1 — Sync iron-rule changes to WorkBuddy SOUL.md
# Reads I:\AGENTS.md iron-rule section -> rewrites WB SOUL.md marked section
# Usage: powershell -ExecutionPolicy Bypass -File I:\.hermes\scripts\memory\sync_wb_persona.ps1

param([switch]$DryRun)

$ErrorActionPreference = "Stop"
$agentsFile = "I:\AGENTS.md"
$wbSoul = "F:\Users\Administrator\.workbuddy\SOUL.md"
$ts = Get-Date -Format "yyyyMMdd_HHmmss"

if (-not (Test-Path $agentsFile)) { Write-Host "[ERROR] AGENTS.md not found"; exit 1 }
if (-not (Test-Path $wbSoul)) { Write-Host "[ERROR] WB SOUL.md not found"; exit 1 }

# Backup
if (-not $DryRun) {
    $bak = "$wbSoul.bak_$ts"
    Copy-Item $wbSoul $bak -Force
    Write-Host "Backup: $bak" -ForegroundColor Gray
}

# Read AGENTS.md and extract iron-rule section
$agentsContent = Get-Content $agentsFile -Raw -Encoding UTF8
# Find the iron-rules section (between "## ⛔" and "## 关键路径")
$pattern = '(?s)(## ⛔.*?)(## 关键路径)'
$m = [regex]::Match($agentsContent, $pattern)
if (-not $m.Success) { Write-Host "[ERROR] Could not find iron-rule section in AGENTS.md"; exit 1 }

$ironRules = $m.Groups[1].Value
Write-Host "Extracted iron-rules: $($ironRules.Length) chars" -ForegroundColor Green

# Read current WB SOUL.md
$soulContent = Get-Content $wbSoul -Raw -Encoding UTF8

# Replace the marked section in SOUL.md
# The section is between "<!-- WB_IRON_RULES_START -->" and "<!-- WB_IRON_RULES_END -->"
$startMarker = "<!-- WB_IRON_RULES_START -->"
$endMarker = "<!-- WB_IRON_RULES_END -->"

if ($soulContent.Contains($startMarker) -and $soulContent.Contains($endMarker)) {
    $before = $soulContent.Substring(0, $soulContent.IndexOf($startMarker))
    $after = $soulContent.Substring($soulContent.IndexOf($endMarker) + $endMarker.Length)
    $newSoul = $before + $startMarker + "`r`n" + $ironRules + "`r`n" + $endMarker + $after
} else {
    Write-Host "[WARN] Markers not found in SOUL.md, appending at end" -ForegroundColor Yellow
    $newSoul = $soulContent + "`r`n`r`n" + $startMarker + "`r`n" + $ironRules + "`r`n" + $endMarker + "`r`n"
}

if ($DryRun) {
    Write-Host "  [DRY RUN] Would update $wbSoul ($($newSoul.Length) bytes)" -ForegroundColor Yellow
} else {
    [System.IO.File]::WriteAllText($wbSoul, $newSoul, [System.Text.UTF8Encoding]::new($false))
    Write-Host "Updated: $wbSoul ($($newSoul.Length) bytes)" -ForegroundColor Green
}
Write-Host "WB persona sync complete."
