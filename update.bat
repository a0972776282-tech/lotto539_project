@echo off
chcp 65001 >nul
cd /d "%~dp0"
venv\Scripts\python.exe update_data.py
if errorlevel 1 exit /b 1
echo 資料同步與回測完成。雲端更新由 GitHub Actions 執行。
pause
