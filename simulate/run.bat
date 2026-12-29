@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"

echo ============================================
echo  ESP32-Eyes Live Python Simulator
echo ============================================

set "PY_CMD="

:: 1. Check py launcher first (ignores Microsoft Store python.exe stub)
py -3 --version >nul 2>&1
if %errorlevel%==0 (
    set "PY_CMD=py -3"
)

:: 2. Check python in PATH (verify it actually runs --version)
if not defined PY_CMD (
    python --version >nul 2>&1
    if %errorlevel%==0 (
        set "PY_CMD=python"
    )
)

:: 3. Check python3 in PATH
if not defined PY_CMD (
    python3 --version >nul 2>&1
    if %errorlevel%==0 (
        set "PY_CMD=python3"
    )
)

:: 4. Check standard Windows Python installation folders
if not defined PY_CMD (
    for /d %%D in ("%LocalAppData%\Programs\Python\Python3*") do (
        if exist "%%~D\python.exe" set "PY_CMD=%%~D\python.exe"
    )
)
if not defined PY_CMD (
    for /d %%D in ("C:\Python3*") do (
        if exist "%%~D\python.exe" set "PY_CMD=%%~D\python.exe"
    )
)

if not defined PY_CMD (
    echo [ERROR] Python 3 not found on this system!
    echo Please install Python 3 from https://www.python.org/downloads/
    echo ^(Check "Add Python to PATH" during installation.^)
    pause
    exit /b 1
)

echo Using: %PY_CMD%
"%PY_CMD%" -u sim.py
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Simulator exited with code %errorlevel%.
    pause
    exit /b %errorlevel%
)
exit /b 0
