@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "CHECK=import sys, platform; sys.exit(0 if platform.python_implementation() == 'CPython' and sys.version_info[:2] == (3, 12) else 1)"
set "PY=py -3.12"
call %PY% -c "%CHECK%" >nul 2>&1
if not errorlevel 1 goto found
set "PY=python"
call %PY% -c "%CHECK%" >nul 2>&1
if not errorlevel 1 goto found
echo Python 3.12 was not found.
echo Install Python 3.12 from https://www.python.org/downloads/windows/
echo (tick "Add python.exe to PATH") and run this file again.
goto failed

:found
echo [1/3] Creating the environment ...
call %PY% -m venv --clear .venv
if errorlevel 1 goto error
echo [2/3] Installing the packages (takes a few minutes) ...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 goto error
echo [3/3] Downloading the face model ...
".venv\Scripts\python.exe" scripts\download_model.py
if errorlevel 1 goto error
echo.
echo Done. Now start the app with start.bat.
pause
exit /b 0

:error
echo.
echo Something went wrong. Check your internet connection, quit the app and try again.
:failed
pause
exit /b 1
