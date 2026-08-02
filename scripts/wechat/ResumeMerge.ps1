# Resume merge of remaining 4 directories into main dir
# Uses Start-Process for independence from terminal session
$ErrorActionPreference = "Continue"

$MainDir = "F:\Users\Administrator\Documents\xwechat_files"
$LogDir = "J:\SystemBackup\WeChat_Consolidation_Backup_20260625"
$ReportLog = Join-Path $LogDir "merge_resume_report.log"

"=== Resume merge started at $(Get-Date) ===" | Out-File $ReportLog -Encoding UTF8

$Sources = @(
    @{ Path = "G:\Users\Administrator\xwechat_files"; Note = "G-root" }
    @{ Path = "D:\Users\Administrator\AppData\Roaming\Tencent\xwechat\xwechat_files"; Note = "D-AppData" }
    @{ Path = "D:\Users\Administrator\xwechat_files"; Note = "D-root" }
    @{ Path = "J:\SystemBackup_20260506\03_UserData\Documents\xwechat_files"; Note = "J-backup" }
)

foreach ($src in $Sources) {
    $srcPath = $src.Path
    $note = $src.Note
    $logFile = Join-Path $LogDir "merge_resume_$note.log"

    "[$(Get-Date)] Merging $note from $srcPath" | Out-File $ReportLog -Append -Encoding UTF8

    if (-not (Test-Path $srcPath)) {
        "[$note] SOURCE GONE, skip" | Out-File $ReportLog -Append -Encoding UTF8
        continue
    }

    # robocopy with /XO (exclude older), so newer files in source win
    $args = @($srcPath, $MainDir, "/E", "/XO", "/COPY:DAT", "/R:1", "/W:1", "/NFL", "/NDL", "/NP", "/XJ", "/LOG:$logFile")
    "[$note] robocopy args: $args" | Out-File $ReportLog -Append -Encoding UTF8

    $proc = Start-Process -FilePath "robocopy.exe" -ArgumentList $args -Wait -NoNewWindow -PassThru
    "[$note] robocopy exit code: $($proc.ExitCode)" | Out-File $ReportLog -Append -Encoding UTF8

    # robocopy exit code 0-7 is success, 8+ is failure
    if ($proc.ExitCode -lt 8) {
        "[$note] SUCCESS" | Out-File $ReportLog -Append -Encoding UTF8
    } else {
        "[$note] FAILED with exit code $($proc.ExitCode)" | Out-File $ReportLog -Append -Encoding UTF8
    }
}

"=== Resume merge completed at $(Get-Date) ===" | Out-File $ReportLog -Append -Encoding UTF8
Write-Output "DONE - check $ReportLog"
