@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo IVRA environment not found. Run setup.bat first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r requirements-vosk.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" scripts\download_vosk_model.py
if errorlevel 1 goto failed

echo.
echo To select Vosk, change IVRA_ASR_BACKEND=vosk in .env.
pause
exit /b 0
:failed
echo Vosk fallback setup failed. Read the error above.
pause
exit /b 1
