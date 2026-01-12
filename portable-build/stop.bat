@echo off
echo Stopping services...
taskkill /FI "WINDOWTITLE eq AI Stock Agent*" /F >nul 2>&1
taskkill /IM python.exe /F >nul 2>&1
echo Done.
pause
