@echo off
cd /d "%~dp0"
where pythonw >nul 2>&1 || (echo Python not found. Install Python 3.10+ and tick "Add to PATH". & pause & exit /b 1)
start "" pythonw "src\atf\tools\atf_ui.py"
