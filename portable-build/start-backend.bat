@echo off
REM Backend startup script
cd /d C:\AGYY\stock_agent\portable-build
set PYTHONPATH=C:\AGYY\stock_agent\portable-build\python\Lib\site-packages;C:\AGYY\stock_agent\portable-build\python\Lib
set PYTHONHOME=C:\AGYY\stock_agent\portable-build\python
set PATH=C:\AGYY\stock_agent\portable-build\python;%PATH%

echo Starting Backend...
echo PYTHONPATH=%PYTHONPATH%
echo.

python\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000

pause
