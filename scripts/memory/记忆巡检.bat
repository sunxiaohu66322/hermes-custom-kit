@echo off
chcp 65001 >nul
cd /d "I:\.hermes\scripts\memory"
echo ============================================
echo   记忆胶囊巡检(抄 OpenClaw 梦境功能)
echo ============================================
echo.
python decay_scan.py --report
echo.
echo 巡检完成。报告在 I:\.hermes\memories\decay-report-今日.md
echo 15秒后自动关闭...
timeout /t 15 >nul
