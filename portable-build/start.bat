@echo off
echo ============================================
echo AI Stock Agent - Starting Services
echo ============================================
echo.

if not exist ".env" (
    echo Creating .env file...
    copy .env.example .env >nul 2>&1
    echo.
    echo IMPORTANT: Edit .env with your API key!
    echo.
    notepad .env
    echo.
    echo After saving the key, run this script again.
    pause
    exit /b 1
)

echo [1/2] Starting backend...
start "AI Stock Backend" /D "%~dp0" start-backend.bat

echo Waiting for backend...
timeout /t 10 /nobreak >nul

echo.
echo [2/2] Starting frontend...
start "AI Stock Frontend" /D "%~dp0" start-frontend.bat

timeout /t 5 /nobreak >nul

echo.
echo ============================================
echo Services Started!
echo ============================================
echo.
echo Access URLs:
echo   Frontend: http://localhost:8501
echo   Backend:  http://localhost:8000/docs
echo.
echo.
echo To stop services, run: stop.bat
echo.
echo Press any key to open browser...
pause >nul

start http://localhost:8501

echo.
echo Services are running in separate windows.
echo.
pause
