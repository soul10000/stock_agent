@echo off
cd /d C:\AGYY\stock_agent\portable-build

echo Installing pip to portable Python...
echo.

REM Download get-pip.py
powershell -Command "Invoke-WebRequest -Uri 'https://bootstrap.pypa.io/get-pip.py' -OutFile 'get-pip.py'"

REM Install pip
python\python.exe get-pip.py --target python\Lib\site-packages

echo.
echo Installing dependencies...
echo.

REM Install core dependencies
python\python.exe -m pip install fastapi uvicorn streamlit dashscope pydantic sqlalchemy --target python\Lib\site-packages --index-url https://pypi.tuna.tsinghua.edu.cn/simple

echo.
echo Installing additional dependencies...
python\python.exe -m pip install python-multipart aiohttp python-dotenv --target python\Lib\site-packages --index-url https://pypi.tuna.tsinghua.edu.cn/simple

echo.
echo Installing Streamlit components...
python\python.exe -m pip install streamlit-chat --target python\Lib\site-packages --index-url https://pypi.tuna.tsinghua.edu.cn/simple

echo.
echo ============================================
echo Installation Complete!
echo ============================================
echo.
pause
