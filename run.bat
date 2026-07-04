@echo off
net session >nul 2>&1
if %errorLevel% == 0 (
    goto :admin
) else (
    goto :elevate
)

:elevate
echo [STATUS] Requesting administrative privileges...
powershell -Command "Start-Process '%~0' -Verb RunAs"
exit /b

:admin
cd /d "%~dp0"
echo [STATUS] Administrative privileges confirmed!

SET VENV_DIR=venv

if not exist %VENV_DIR% (
    echo [SETUP] Creating virtual environment...
    python -m venv %VENV_DIR%
)

echo [SETUP] Activating virtual environment...
call %VENV_DIR%\Scripts\activate

echo [SETUP] Checking and installing requirements...
python -m pip install --upgrade pip
pip install -r requirements.txt

echo.
echo [SERVER] Starting pypad Server...
echo [SERVER] Press Ctrl+C in this terminal to stop.
echo.

python server.py

echo.
echo [CLEANUP] Deactivating virtual environment...
call deactivate
echo [CLEANUP] Exiting.
pause
