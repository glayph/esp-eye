@echo off
setlocal
cd /d "%~dp0"

echo Installing optional laptop Mic + Camera packages for ESP32-Eyes Simulator...
py -3 -m pip install -r requirements.txt 2>nul || python -m pip install -r requirements.txt
pause
