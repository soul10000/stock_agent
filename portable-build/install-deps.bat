@echo off
cd /d C:\AGYY\stock_agent\portable-build

echo ============================================
echo Installing Python Dependencies
echo ============================================
echo.

set PYTHONPATH=%~dp0python\Lib\site-packages;%~dp0python\Lib
set PYTHONHOME=%~dp0python

echo Installing pip and setuptools...
python\python.exe get-pip.py --target python\Lib\site-packages

echo.
echo Installing core packages (this will take 10-15 minutes)...
echo.

echo [1/20] Installing idna...
python\python.exe -m pip install idna --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: idna

echo [2/20] Installing certifi...
python\python.exe -m pip install certifi --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: certifi

echo [3/20] Installing urllib3...
python\python.exe -m pip install urllib3 --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: urllib3

echo [4/20] Installing charset-normalizer...
python\python.exe -m pip install charset-normalizer --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: charset-normalizer

echo [5/20] Installing requests...
python\python.exe -m pip install requests --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: requests

echo [6/20] Installing sniffio...
python\python.exe -m pip install sniffio --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: sniffio

echo [7/20] Installing frozenlist...
python\python.exe -m pip install frozenlist --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: frozenlist

echo [8/20] Installing aiohttp...
python\python.exe -m pip install aiohttp --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: aiohttp

echo [9/20] Installing attrs...
python\python.exe -m pip install attrs --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: attrs

echo [10/20] Installing pydantic-core...
python\python.exe -m pip install pydantic-core --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: pydantic-core

echo [11/20] Installing pydantic...
python\python.exe -m pip install pydantic --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: pydantic

echo [12/20] Installing starlette...
python\python.exe -m pip install starlette --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: starlette

echo [13/20] Installing fastapi...
python\python.exe -m pip install fastapi --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: fastapi

echo [14/20] Installing click...
python\python.exe -m pip install click --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: click

echo [15/20] Installing h11...
python\python.exe -m pip install h11 --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: h11

echo [16/20] Installing anyio...
python\python.exe -m pip install anyio --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: anyio

echo [17/20] Installing uvicorn...
python\python.exe -m pip install uvicorn --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: uvicorn

echo [18/20] Installing typing_extensions...
python\python.exe -m pip install typing_extensions --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: typing_extensions

echo [19/20] Installing altair...
python\python.exe -m pip install altair --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: altair

echo [20/20] Installing streamlit...
python\python.exe -m pip install streamlit --target python\Lib\site-packages --no-cache-dir
if errorlevel 1 echo Failed: streamlit

echo.
echo ============================================
echo Installation Complete!
echo ============================================
echo.

echo Verifying installation...
python\python.exe -c "import sys; sys.path.insert(0, 'python/Lib/site-packages'); import uvicorn; import fastapi; import streamlit; print('All core modules OK!')"
echo.

echo Site-packages now has:
dir /b python\Lib\site-packages | find /c /v ""

echo.
pause
