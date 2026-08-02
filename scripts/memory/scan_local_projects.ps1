# scan_local_projects.ps1
# Scan code projects on local 103 node and emit JSON.
# Output: project_inventory_local.json (consumed by merge step)

$ErrorActionPreference = 'Continue'
$OutputEncoding = [System.Text.Encoding]::UTF8

# ---- config ----
$targets = @(
    @{ Path = 'D:\SimonApp\apps'; Recurse = $true;  Label = '103-D-SimonApp-apps' },
    @{ Path = 'D:\SimonApp';     Recurse = $false; Label = '103-D-SimonApp-root' },
    @{ Path = 'I:\';             Recurse = $false; Label = '103-I-root' }
)

$excludeDirNames = @('node_modules', '.venv', 'venv', '__pycache__', '.git', '.pytest_cache', 'dist', 'build', '.cache', '.next', '.nuxt', 'target', 'vendor', 'site-packages')

# code file extensions -> language label
$extToLang = @{
    '.py'   = 'Python'
    '.js'   = 'JavaScript'
    '.mjs'  = 'JavaScript'
    '.cjs'  = 'JavaScript'
    '.ts'   = 'TypeScript'
    '.tsx'  = 'TypeScript'
    '.jsx'  = 'JavaScript'
    '.php'  = 'PHP'
    '.go'   = 'Go'
    '.rs'   = 'Rust'
    '.vue'  = 'Vue'
}

$codeExtensions = $extToLang.Keys
$projectMarkers = @('package.json', 'requirements.txt', 'pyproject.toml', 'go.mod', 'Cargo.toml', 'composer.json', 'setup.py')

$now = Get-Date
$results = New-Object System.Collections.ArrayList

function Test-IsCodeProject {
    param([string]$dirPath)
    foreach ($m in $projectMarkers) {
        if (Test-Path (Join-Path $dirPath $m)) { return $true }
    }
    try {
        $topFiles = Get-ChildItem -Path $dirPath -File -ErrorAction SilentlyContinue
        foreach ($f in $topFiles) {
            if ($codeExtensions -contains $f.Extension.ToLower()) { return $true }
        }
    } catch { }
    return $false
}

function Get-ProjectInfo {
    param([string]$dirPath, [string]$label)

    $langCount = @{}
    $totalCodeFiles = 0
    $latestMtime = [datetime]::MinValue

    # Build exclude path fragments (OS-specific separator)
    $excludeFragments = $excludeDirNames | ForEach-Object { "\$_\" }

    try {
        $allFiles = Get-ChildItem -Path $dirPath -File -Recurse -ErrorAction SilentlyContinue
        foreach ($file in $allFiles) {
            $rel = $file.FullName.Substring($dirPath.Length)
            $skip = $false
            foreach ($frag in $excludeFragments) {
                if ($rel -like "*$frag*") { $skip = $true; break }
            }
            if ($skip) { continue }

            $ext = $file.Extension.ToLower()
            if ($codeExtensions -contains $ext) {
                $totalCodeFiles++
                if ($langCount.ContainsKey($ext)) { $langCount[$ext]++ } else { $langCount[$ext] = 1 }
            }
            if ($file.LastWriteTime -gt $latestMtime) { $latestMtime = $file.LastWriteTime }
        }
    } catch { }

    if ($totalCodeFiles -eq 0) { return $null }

    # primary language by file count
    $primaryExt = ($langCount.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 1).Name
    $primaryLang = $extToLang[$primaryExt]
    if (-not $primaryLang) { $primaryLang = $primaryExt }

    $days = ($now - $latestMtime).TotalDays
    if ($days -le 30) { $active = 'active' }
    elseif ($days -le 90) { $active = 'maintaining' }
    else { $active = 'dormant' }

    $codegraph = Test-Path (Join-Path $dirPath '.codegraph')

    $info = [ordered]@{
        path               = $dirPath
        node               = $label
        language           = $primaryLang
        last_modified      = $latestMtime.ToString('yyyy-MM-dd HH:mm:ss')
        days_since_modified = [math]::Round($days, 1)
        active             = $active
        codegraph_indexed  = $codegraph
        file_count         = $totalCodeFiles
    }
    return $info
}

foreach ($t in $targets) {
    $tpath = $t.Path
    if (-not (Test-Path $tpath)) { continue }
    $children = Get-ChildItem -Path $tpath -Directory -ErrorAction SilentlyContinue
    foreach ($child in $children) {
        if ($excludeDirNames -contains $child.Name) { continue }
        if (-not (Test-IsCodeProject -dirPath $child.FullName)) { continue }
        $info = Get-ProjectInfo -dirPath $child.FullName -label $t.Label
        if ($info) { [void]$results.Add($info) }
    }
}

# sort: active > maintaining > dormant, then by days asc
$activeOrder = @{ 'active' = 0; 'maintaining' = 1; 'dormant' = 2 }
$sorted = $results | Sort-Object { $activeOrder[$_.active] }, { $_.days_since_modified }

$out = [ordered]@{
    generated_at = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
    node          = '103-local'
    total_count   = $sorted.Count
    by_active     = @($sorted | Group-Object active | ForEach-Object { [ordered]@{ name = $_.Name; count = $_.Count } })
    by_node       = @($sorted | Group-Object node | ForEach-Object { [ordered]@{ name = $_.Name; count = $_.Count } })
    projects      = @($sorted)
}

$outPath = 'I:\.hermes\scripts\memory\project_inventory_local.json'
$out | ConvertTo-Json -Depth 10 | Out-File -FilePath $outPath -Encoding UTF8

Write-Output ("LOCAL_SCAN_DONE count={0} out={1}" -f $sorted.Count, $outPath)
$sorted | ForEach-Object { Write-Output ("  [{0}] {1} lang={2} files={3} days={4} cg={5}" -f $_.active, $_.path, $_.language, $_.file_count, $_.days_since_modified, $_.codegraph_indexed) }
