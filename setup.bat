@echo off
setlocal
cd /d "%~dp0"
title IVRA Phase 2 Setup

echo ================================================
echo        IVRA PHASE 2 - WINDOWS SETUP
echo ================================================
echo.

set "PYTHON_CMD="
py -3.11 --version >nul 2>&1
if not errorlevel 1 set "PYTHON_CMD=py -3.11"
if not defined PYTHON_CMD (
    py -3.12 --version >nul 2>&1
    if not errorlevel 1 set "PYTHON_CMD=py -3.12"
)
if not defined PYTHON_CMD (
    py -3.13 --version >nul 2>&1
    if not errorlevel 1 set "PYTHON_CMD=py -3.13"
)
if not defined PYTHON_CMD (
    py -3.10 --version >nul 2>&1
    if not errorlevel 1 set "PYTHON_CMD=py -3.10"
)
if not defined PYTHON_CMD (
    python --version >nul 2>&1
    if not errorlevel 1 set "PYTHON_CMD=python"
)

if not defined PYTHON_CMD (
    echo ERROR: Python 3.10, 3.11, 3.12, or 3.13 was not found.
    echo Install 64-bit Python and enable the Python launcher or PATH option.
    goto failed
)

echo Using: %PYTHON_CMD%
%PYTHON_CMD% -c "import sys; raise SystemExit(0 if (3,10) <= sys.version_info[:2] < (3,14) else 1)"
if errorlevel 1 (
    echo ERROR: IVRA requires Python 3.10 through 3.13.
    goto failed
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    %PYTHON_CMD% -m venv .venv
    if errorlevel 1 goto failed
)

set "VPY=.venv\Scripts\python.exe"
echo.
echo Updating pip...
"%VPY%" -m pip install --upgrade pip
if errorlevel 1 goto failed

echo.
echo Installing IVRA, Faster-Whisper, audio tools, notebooks, and tests...
"%VPY%" -m pip install -r requirements.txt
if errorlevel 1 goto failed

if not exist ".env" copy ".env.example" ".env" >nul

echo.
echo ================================================
echo       IVRA SETUP COMPLETED SUCCESSFULLY
echo ================================================
echo.
echo The first Faster-Whisper model download is several hundred MB.
set /p DOWNLOAD_MODEL=Download the offline speech model now? [Y/n]: 
if /I not "%DOWNLOAD_MODEL%"=="n" (
    "%VPY%" scripts\download_whisper_model.py
    if errorlevel 1 echo Model download did not finish. You can retry from launch or run it manually.
)

echo.
echo To start IVRA, double-click launch.bat.
echo To open JupyterLab, run notebooks.bat.
echo.
pause
exit /b 0

:failed
echo.
echo IVRA SETUP FAILED. Read the error above and try again.
echo You can close this window after reviewing the error.
pause
exit /b 1
