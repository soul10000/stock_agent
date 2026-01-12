@echo off
REM Frontend startup script
cd /d C:\AGYY\stock_agent\portable-build
set PYTHONPATH=C:\AGYY\stock_agent\portable-build\python\Lib\site-packages;C:\AGYY\stock_agent\portable-build\python\Lib
set PYTHONHOME=C:\AGYY\stock_agent\portable-build\python
set PATH=C:\AGYY\stock_agent\portable-build\python;%PATH%

echo Starting Frontend...
echo PYTHONPATH=%PYTHONPATH%
echo.

python\python.exe -m streamlit run frontend/streamlit_app.py --server.address=0.0.0.0 --server.port=8501

pause
