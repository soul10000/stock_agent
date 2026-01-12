@echo off
cd /d "%~dp0"

echo.
echo ========================================
echo   AI Stock Agent - Launcher
echo ========================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found
    echo.
    pause
    exit /b 1
)

echo [INFO] Current dir: %CD%
echo.

REM Check .env file
if not exist .env (
    echo [WARNING] .env file not found
    echo Please copy .env.example to .env and configure API keys
    echo.
    pause
    exit /b 1
)

REM Check dependencies
echo [CHECK] Verifying dependencies...
python -c "import fastapi, streamlit" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Missing dependencies, run: pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)

REM Start backend
echo [START] Starting Backend API...
start "Backend API" cmd /k "python -m backend.main"
echo         Backend: http://localhost:8000
echo         API Docs: http://localhost:8000/docs
echo.

REM Wait for backend
timeout /t 3 /nobreak >nul

REM Start frontend
echo [START] Starting Frontend...
start "Frontend" cmd /k "streamlit run frontend/streamlit_app.py"
echo         Frontend: http://localhost:8501
echo.

echo ========================================
echo   All services started!
echo ========================================
echo.
echo Press any key to close this window (services will keep running)
pause >nul
