# merge_inventory.ps1
# Merge local + 101 inventory into final project_inventory.json

$ErrorActionPreference = 'Stop'
$OutputEncoding = [System.Text.Encoding]::UTF8

$localPath = 'I:\.hermes\scripts\memory\project_inventory_local.json'
$remotePath = 'I:\.hermes\scripts\memory\project_inventory_101.json'
$finalPath  = 'I:\.hermes\scripts\memory\project_inventory.json'

if (-not (Test-Path $localPath))  { throw "local inventory missing: $localPath" }
if (-not (Test-Path $remotePath)) { throw "remote inventory missing: $remotePath" }

$localJson  = Get-Content $localPath  -Raw -Encoding UTF8 | ConvertFrom-Json
$remoteJson = Get-Content $remotePath -Raw -Encoding UTF8 | ConvertFrom-Json

$all = @()
$all += $localJson.projects
$all += $remoteJson.projects

# active order
$activeOrder = @{ 'active' = 0; 'maintaining' = 1; 'dormant' = 2 }
$sorted = $all | Sort-Object { $activeOrder[$_.active] }, { $_.days_since_modified }

# build stats
$byActive = $sorted | Group-Object active | ForEach-Object { [ordered]@{ name = $_.Name; count = $_.Count } }
$byNode   = $sorted | Group-Object node   | ForEach-Object { [ordered]@{ name = $_.Name; count = $_.Count } }
$byLang   = $sorted | Group-Object language | ForEach-Object { [ordered]@{ name = $_.Name; count = $_.Count } }

$final = [ordered]@{
    generated_at = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
    total_count  = $sorted.Count
    summary      = [ordered]@{
        by_active = @($byActive)
        by_node   = @($byNode)
        by_language = @($byLang)
    }
    projects     = @($sorted)
}

$final | ConvertTo-Json -Depth 10 | Out-File -FilePath $finalPath -Encoding UTF8

Write-Output ("MERGE_DONE total={0} final={1}" -f $sorted.Count, $finalPath)
Write-Output ""
Write-Output "=== By Active ==="
$byActive | ForEach-Object { Write-Output ("  {0}: {1}" -f $_.name, $_.count) }
Write-Output ""
Write-Output "=== By Node ==="
$byNode | ForEach-Object { Write-Output ("  {0}: {1}" -f $_.name, $_.count) }
Write-Output ""
Write-Output "=== By Language ==="
$byLang | ForEach-Object { Write-Output ("  {0}: {1}" -f $_.name, $_.count) }
