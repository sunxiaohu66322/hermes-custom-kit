@echo off
REM codex_pre_exit_hook.bat - Codex Desktop turn-ended notify hook
REM Runs pre_exit_archive.py before allowing Codex to exit
set PYTHON=python
set SCRIPTS_DIR=I:\.hermes\scripts\memory
%PYTHON% "%SCRIPTS_DIR%\pre_exit_archive.py" --agent codex-desktop --cwd "%CD%" 2>nul
