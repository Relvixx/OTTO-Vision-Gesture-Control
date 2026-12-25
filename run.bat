@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv
    if errorlevel 1 exit /b 1
)
REM Install pinned dependencies; rerun if requirements change by removing the marker.
if not exist ".venv\.requirements-installed" (
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    if errorlevel 1 exit /b 1
    type nul > ".venv\.requirements-installed"
)
.venv\Scripts\python.exe Hand_Gesture.py %*
if errorlevel 1 pause
