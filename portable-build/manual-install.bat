@echo off
cd /d C:\AGYY\stock_agent\portable-build

echo ============================================
echo Manual Installation for Portable Python
echo ============================================
echo.

REM Set environment
set PYTHONPATH=%~dp0python\Lib\site-packages;%~dp0python\Lib
set PYTHONHOME=%~dp0python
set PATH=%~dp0python;%PATH%

echo Checking site-packages directory...
if not exist "python\Lib\site-packages\pip" (
    echo pip not found, installing...
    powershell -Command "Invoke-WebRequest -Uri 'https://bootstrap.pypa.io/get-pip.py' -OutFile 'get-pip.py'"
    python\python.exe get-pip.py --target python\Lib\site-packages
)

echo.
echo Installing core packages...
echo.

REM Install each package individually with error checking
echo [1/10] Installing wheel...
python\python.exe -m pip install wheel --target python\Lib\site-packages --index-url https://pypi.tuna.tsinghua.edu.cn/simple

echo [2/10] Installing setuptools...
python\python.exe -m pip install setuptools --target python\Lib\site-packages --index-url https://pypi.tuna.tsinghua.edu.cn/simple

echo [3/10] Installing pydantic...
python\python.exe -m pip install pydantic --target python\Lib\site-packages --index-url https://pypi.tuna.tsinghua.edu.cn/simple

echo [4/10] Installing fastapi...
python\python.exe -m pip install fastapi --target python\Lib\site-packages --index-url https://pypi.tuna.tsinghua.edu.cn/simple

echo [5/10] Installing uvicorn...
python\python.exe -m pip install uvicorn --target python\Lib\site-packages --index-url https://pypi.tuna.tsinghua.edu.cn/simple

echo [6/10] Installing starlette...
python\python.exe -m pip install starlette --target python\Lib\site-packages --index-url https://pypi.tuna.tsinghua.edu.cn/simple

echo [7/10] Installing streamlit...
python\python.exe -m pip install streamlit --target python\Lib\site-packages --index-url https://pypi.tuna.tsinghua.edu.cn/simple

echo [8/10] Installing click...
python\python.exe -m pip install click --target python\Lib\site-packages --index-url https://pypi.tuna.tsinghua.edu.cn/simple

echo [9/10] Installing altair...
python\python.exe -m pip install altair --target python\Lib\site-packages --index-url https://pypi.tuna.tsinghua.edu.cn/simple

echo [10/10] Installing typing_extensions...
python\python.exe -m pip install typing_extensions --target python\Lib\site-packages --index-url https://pypi.tuna.tsinghua.edu.cn/simple

echo.
echo ============================================
echo Testing installation...
echo ============================================
echo.

echo Testing Python...
python\python.exe --version

echo.
echo Testing uvicorn...
python\python.exe -c "import uvicorn; print('uvicorn OK')"

echo.
echo Testing fastapi...
python\python.exe -c "import fastapi; print('fastapi OK')"

echo.
echo Testing streamlit...
python\python.exe -c "import streamlit; print('streamlit OK')"

echo.
echo ============================================
echo Done!
echo ============================================
echo.
pause
