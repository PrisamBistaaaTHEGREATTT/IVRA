@echo off
setlocal
cd /d "%~dp0"
title IVRA Phase 2

if not exist ".venv\Scripts\python.exe" (
    echo IVRA environment not found. Run setup.bat first.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" main.py
if errorlevel 1 (
    echo.
    echo IVRA stopped with an error. Check logs\ivra.log for details.
    pause
)
