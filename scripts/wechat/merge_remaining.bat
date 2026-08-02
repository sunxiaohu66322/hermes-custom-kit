@echo off
set MAIN=F:\Users\Administrator\Documents\xwechat_files
set LOG=J:\SystemBackup\WeChat_Consolidation_Backup_20260625

echo === Start sequential merge at %date% %time% === >> "%LOG%\merge_remaining_sequence.log"

echo [D-AppData] start %time% >> "%LOG%\merge_remaining_sequence.log"
robocopy "D:\Users\Administrator\AppData\Roaming\Tencent\xwechat\xwechat_files" "%MAIN%" /E /XO /COPY:DAT /R:1 /W:1 /NFL /NDL /NP /XJ /LOG:"%LOG%\merge_resume_D-AppData.log"
echo [D-AppData] exit=%ERRORLEVEL% %time% >> "%LOG%\merge_remaining_sequence.log"

echo [D-root] start %time% >> "%LOG%\merge_remaining_sequence.log"
robocopy "D:\Users\Administrator\xwechat_files" "%MAIN%" /E /XO /COPY:DAT /R:1 /W:1 /NFL /NDL /NP /XJ /LOG:"%LOG%\merge_resume_D-root.log"
echo [D-root] exit=%ERRORLEVEL% %time% >> "%LOG%\merge_remaining_sequence.log"

echo [J-backup] start %time% >> "%LOG%\merge_remaining_sequence.log"
robocopy "J:\SystemBackup_20260506\03_UserData\Documents\xwechat_files" "%MAIN%" /E /XO /COPY:DAT /R:1 /W:1 /NFL /NDL /NP /XJ /LOG:"%LOG%\merge_resume_J-backup.log"
echo [J-backup] exit=%ERRORLEVEL% %time% >> "%LOG%\merge_remaining_sequence.log"

echo === ALL DONE at %date% %time% === >> "%LOG%\merge_remaining_sequence.log"
echo DONE > "%LOG%\MERGE_REMAINING_DONE.flag"
