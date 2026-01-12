@echo off
cd /d C:\AGYY\stock_agent\portable-build

echo ============================================
echo Diagnostic Script
echo ============================================
echo.

echo [1] Checking Python...
python\python.exe --version
echo.

echo [2] Checking site-packages directory...
dir /b python\Lib\site-packages | findstr /i "uvicorn fastapi streamlit"
echo.

echo [3] Testing module imports...
echo Testing uvicorn:
python\python.exe -c "import sys; sys.path.insert(0, 'python/Lib/site-packages'); import uvicorn; print('uvicorn OK')" 2>&1
echo.

echo Testing fastapi:
python\python.exe -c "import sys; sys.path.insert(0, 'python/Lib/site-packages'); import fastapi; print('fastapi OK')" 2>&1
echo.

echo Testing streamlit:
python\python.exe -c "import sys; sys.path.insert(0, 'python/Lib/site-packages'); import streamlit; print('streamlit OK')" 2>&1
echo.

echo [4] Site-packages file count:
dir /b python\Lib\site-packages | find /c /v ""
echo.

echo [5] Last 20 files in site-packages:
dir /b python\Lib\site-packages | more +0
echo.

pause
