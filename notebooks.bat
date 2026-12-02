@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo IVRA environment not found. Run setup.bat first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m jupyter lab notebooks
