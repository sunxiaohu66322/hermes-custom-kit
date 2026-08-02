<#
.SYNOPSIS
  WeChat chat history consolidation script
.DESCRIPTION
  Consolidate scattered xwechat_files copies from D/F/G/H/J drives into F drive main dir.
  Strategy: robocopy /E /XO (newer overwrites older, keep all unique files)
  Archive first, merge second, delete last (with -DeleteDuplicates).
.PARAMETER DryRun
  Print what would be done, no actual file operations.
.PARAMETER ArchiveOnly
  Only archive copies to J drive, no merge, no delete.
.PARAMETER DeleteDuplicates
  After merge, delete duplicate directories. Use only after verification.
#>
[CmdletBinding()]
param(
    [switch]$DryRun,
    [switch]$ArchiveOnly,
    [switch]$DeleteDuplicates
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

# ========== Config ==========
$MainDir = "F:\Users\Administrator\Documents\xwechat_files"
$ArchiveBase = "J:\SystemBackup\WeChat_Consolidation_Backup_20260625"

# Duplicate directories (sorted newest first for merge priority)
$Duplicates = @(
    @{ Path = "F:\Users\TEMP\Documents\xwechat_files"; Note = "TEMP-user-newest-20260624" }
    @{ Path = "G:\Users\Administrator\Documents\xwechat_files"; Note = "G-Docs-newest-20260624" }
    @{ Path = "H:\Users\Administrator\AppData\Roaming\Tencent\xwechat\xwechat_files"; Note = "H-AppData-20260623" }
    @{ Path = "G:\Users\Administrator\xwechat_files"; Note = "G-root-20260623" }
    @{ Path = "D:\Users\Administrator\AppData\Roaming\Tencent\xwechat\xwechat_files"; Note = "D-AppData-20260624-morning" }
    @{ Path = "D:\Users\Administrator\xwechat_files"; Note = "D-root-old-20260311" }
    @{ Path = "J:\SystemBackup_20260506\03_UserData\Documents\xwechat_files"; Note = "J-backup-20260506" }
)

# Old WeChat Files (only applet cache, no chat history, archive+delete)
$OldWeChatFiles = @(
    "G:\Users\Administrator\Documents\WeChat Files",
    "H:\Users\Administrator\Documents\WeChat Files",
    "J:\SystemBackup_20260506\03_UserData\Documents\WeChat Files"
)

# ========== Helpers ==========
function Write-Section($msg) {
    Write-Host ""
    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host "  $msg" -ForegroundColor Cyan
    Write-Host "==========================================" -ForegroundColor Cyan
}
function Write-OK($msg)    { Write-Host "  [OK]   $msg" -ForegroundColor Green }
function Write-Warn($msg)  { Write-Host "  [WARN] $msg" -ForegroundColor Yellow }
function Write-Err($msg)   { Write-Host "  [ERR]  $msg" -ForegroundColor Red }
function Write-Info($msg)  { Write-Host "  [INFO] $msg" -ForegroundColor Gray }

function Get-DirSizeMB($path) {
    if (-not (Test-Path $path)) { return 0 }
    $sum = (Get-ChildItem $path -Recurse -Force -ErrorAction SilentlyContinue |
            Measure-Object -Property Length -Sum).Sum
    if (-not $sum) { return 0 }
    return [math]::Round($sum / 1MB, 2)
}
function Get-DirFileCount($path) {
    if (-not (Test-Path $path)) { return 0 }
    return (Get-ChildItem $path -Recurse -File -Force -ErrorAction SilentlyContinue |
            Measure-Object).Count
}

# ========== Step 0: Pre-check ==========
Write-Section "Step 0: Pre-check"

$procs = Get-Process | Where-Object { $_.Name -match 'wechat|weixin' }
if ($procs) {
    Write-Err "WeChat process still running, abort:"
    $procs | Select-Object Name, Id | Format-Table -AutoSize
    exit 1
}
Write-OK "All WeChat processes closed"

if (-not (Test-Path $MainDir)) {
    Write-Err "Main dir not exist: $MainDir"
    exit 1
}
$mainInfo = Get-Item $MainDir -Force
Write-OK "Main dir: $MainDir"
Write-Info "  LastWrite: $($mainInfo.LastWriteTime)"

if (-not (Test-Path $ArchiveBase)) {
    Write-Info "Create archive dir: $ArchiveBase"
    if (-not $DryRun) {
        New-Item -Path $ArchiveBase -ItemType Directory -Force | Out-Null
    }
} else {
    Write-OK "Archive dir exists: $ArchiveBase"
}

# ========== Step 1: Archive all duplicates ==========
Write-Section "Step 1: Archive duplicates to J drive"

foreach ($dup in $Duplicates) {
    $src = $dup.Path
    $note = $dup.Note
    if (-not (Test-Path $src)) {
        Write-Warn "Skip (not exist): $src"
        continue
    }
    $archiveName = ($src -replace '[:\\]', '_')
    $archivePath = Join-Path $ArchiveBase $archiveName
    Write-Info "Archive: $src"
    Write-Info "  -> $archivePath"
    Write-Info "  Note: $note"

    if ($DryRun) {
        Write-Info "  [DRY-RUN] skip"
        continue
    }
    $logFile = Join-Path $ArchiveBase "robocopy_archive_$archiveName.log"
    & robocopy $src $archivePath /E /COPY:DAT /R:1 /W:1 /NFL /NDL /NP /Log:$logFile | Out-Null
    if ($LASTEXITCODE -lt 8) {
        Write-OK "  Archive done"
    } else {
        Write-Err "  Archive failed robocopy exit=$LASTEXITCODE, log: $logFile"
        exit 1
    }
}

foreach ($old in $OldWeChatFiles) {
    if (-not (Test-Path $old)) {
        Write-Warn "Skip old (not exist): $old"
        continue
    }
    $archiveName = ($old -replace '[:\\]', '_')
    $archivePath = Join-Path $ArchiveBase $archiveName
    Write-Info "Archive old: $old -> $archivePath"
    if (-not $DryRun) {
        $logFile = Join-Path $ArchiveBase "robocopy_archive_$archiveName.log"
        & robocopy $old $archivePath /E /COPY:DAT /R:1 /W:1 /NFL /NDL /NP /Log:$logFile | Out-Null
        if ($LASTEXITCODE -lt 8) { Write-OK "  Archive done" }
        else { Write-Err "  Archive failed exit=$LASTEXITCODE"; exit 1 }
    }
}

if ($DryRun) {
    Write-Section "DRY-RUN done - no files actually copied"
    exit 0
}
if ($ArchiveOnly) {
    Write-Section "ArchiveOnly done - no merge no delete"
    exit 0
}

# ========== Step 2: robocopy merge all duplicates into main dir ==========
Write-Section "Step 2: robocopy merge duplicates into main dir"
Write-Info "Strategy: /E (incl empty) + /XO (newer wins) + /R:1 /W:1"
Write-Info "Main dir: $MainDir"
Write-Info ""

foreach ($dup in $Duplicates) {
    $src = $dup.Path
    $note = $dup.Note
    if (-not (Test-Path $src)) {
        Write-Warn "Skip (not exist): $src"
        continue
    }
    Write-Info "Merge: $src"
    Write-Info "  Note: $note"

    $logName = "robocopy_merge_$($note -replace '[:\\\s]','_').log"
    $logFile = Join-Path $ArchiveBase $logName
    # /E include empty dirs
    # /XO exclude older (let newer overwrite older)
    # /COPY:DAT data+attrib+timestamp (no ACL)
    # /R:1 /W:1 retry 1 wait 1s
    # /NFL /NDL no file/dir list (reduce log)
    # /NP no progress percent
    & robocopy $src $MainDir /E /XO /COPY:DAT /R:1 /W:1 /NFL /NDL /NP /Log:$logFile | Out-Null
    if ($LASTEXITCODE -lt 8) {
        $exitMsg = switch ($LASTEXITCODE) {
            0 { "no change" }
            1 { "files copied" }
            2 { "extra files/dirs" }
            3 { "copied+extra" }
            default { "exit=$LASTEXITCODE" }
        }
        Write-OK "  Merge done ($exitMsg)"
    } else {
        Write-Err "  Merge failed robocopy exit=$LASTEXITCODE"
        Write-Err "  Log: $logFile"
        exit 1
    }
}

# ========== Step 3: Verify main dir integrity ==========
Write-Section "Step 3: Verify main dir integrity"

$wxidDir = Join-Path $MainDir "wxid_vo5lfdcdugjn22_7eba"
if (-not (Test-Path $wxidDir)) {
    Write-Err "wxid dir not exist: $wxidDir"
    exit 1
}
Write-OK "wxid dir exists: $wxidDir"

$msgDir = Join-Path $wxidDir "msg"
if (Test-Path $msgDir) {
    $dbFiles = Get-ChildItem $msgDir -Filter "*.db" -ErrorAction SilentlyContinue
    Write-OK "msg dir exists, db file count: $($dbFiles.Count)"
    if ($dbFiles.Count -eq 0) {
        Write-Warn "  no .db files, chat history may be empty"
    } else {
        $totalDbSize = ($dbFiles | Measure-Object -Property Length -Sum).Sum / 1MB
        Write-Info "  db total size: $([math]::Round($totalDbSize,2)) MB"
    }
} else {
    Write-Warn "msg dir not exist: $msgDir"
}

Write-Info "Counting main dir size (may take 1-2 min)..."
$mainSize = Get-DirSizeMB $MainDir
$mainFiles = Get-DirFileCount $MainDir
Write-OK "Main dir final size: $mainSize MB"
Write-OK "Main dir file count: $mainFiles"

# ========== Step 4: Delete duplicates (optional) ==========
if ($DeleteDuplicates) {
    Write-Section "Step 4: Delete duplicate directories"
    foreach ($dup in $Duplicates) {
        $src = $dup.Path
        if (-not (Test-Path $src)) { continue }
        Write-Info "Delete: $src"
        try {
            Remove-Item $src -Recurse -Force -ErrorAction Stop
            Write-OK "  deleted"
        } catch {
            Write-Err "  delete failed: $($_.Exception.Message)"
        }
    }
    foreach ($old in $OldWeChatFiles) {
        if (-not (Test-Path $old)) { continue }
        Write-Info "Delete old: $old"
        try {
            Remove-Item $old -Recurse -Force -ErrorAction Stop
            Write-OK "  deleted"
        } catch {
            Write-Err "  delete failed: $($_.Exception.Message)"
        }
    }
} else {
    Write-Section "Step 4: Skip delete (-DeleteDuplicates not specified)"
    Write-Info "Duplicates merged but NOT deleted. After verification, run:"
    Write-Info "  powershell -File WeChatConsolidate.ps1 -DeleteDuplicates"
}

# ========== Done ==========
Write-Section "Consolidation done"
Write-OK "Main dir: $MainDir"
Write-OK "Archive : $ArchiveBase"
Write-Info ""
Write-Info "Next steps:"
Write-Info "  1. Start WeChat, login wxid_vo5lfdcdugjn22_7eba"
Write-Info "  2. Verify chat history is complete (check oldest sessions)"
Write-Info "  3. If OK, run: powershell -File WeChatConsolidate.ps1 -DeleteDuplicates"
Write-Info "  4. If issue, restore from $ArchiveBase"
