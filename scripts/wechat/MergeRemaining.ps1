$main = "F:\Users\Administrator\Documents\xwechat_files"
$logDir = "J:\SystemBackup\WeChat_Consolidation_Backup_20260625"
$reportLog = Join-Path $logDir "merge_all_report.log"

"=== Start merge at $(Get-Date) ===" | Out-File $reportLog -Encoding UTF8

$sources = @(
    @{ Path = "G:\Users\Administrator\xwechat_files"; Note = "G-root" }
    @{ Path = "D:\Users\Administrator\AppData\Roaming\Tencent\xwechat\xwechat_files"; Note = "D-AppData" }
    @{ Path = "D:\Users\Administrator\xwechat_files"; Note = "D-root" }
    @{ Path = "J:\SystemBackup_20260506\03_UserData\Documents\xwechat_files"; Note = "J-backup" }
)

foreach ($src in $sources) {
    $srcPath = $src.Path
    $note = $src.Note
    if (-not (Test-Path $srcPath)) {
        "[SKIP] Not exist: $srcPath" | Out-File $reportLog -Append -Encoding UTF8
        continue
    }
    "[MERGE] $srcPath ($note) -> $main" | Out-File $reportLog -Append -Encoding UTF8
    $logFile = Join-Path $logDir "merge3_$note.log"
    & robocopy $srcPath $main /E /XO /COPY:DAT /R:1 /W:1 /NFL /NDL /NP /Log:$logFile
    $exitCode = $LASTEXITCODE
    "  exit=$exitCode (0=no change,1=copied,2=extra,3=both,>=8=error)" | Out-File $reportLog -Append -Encoding UTF8
}

# Verify main dir
$mainInfo = Get-Item $main
"=== Done at $(Get-Date) ===" | Out-File $reportLog -Append -Encoding UTF8
"Main dir LastWrite: $($mainInfo.LastWriteTime)" | Out-File $reportLog -Append -Encoding UTF8

# Count files in main dir
$cnt = 0
Get-ChildItem $main -Recurse -File -ErrorAction SilentlyContinue | ForEach-Object { $cnt++ }
"Main dir file count: $cnt" | Out-File $reportLog -Append -Encoding UTF8
