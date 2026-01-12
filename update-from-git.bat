@echo off
echo ============================================
echo Update Project from Git Repository
echo (For Server Use)
echo ============================================
echo.

cd /d C:\AGYY\stock_agent

echo [1/6] Checking if Git is installed...
git --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Git is not installed on this server!
    echo.
    echo Please install Git from: https://git-scm.com/download/win
    echo.
    pause
    exit /b 1
)
git --version
echo.

echo [2/6] Stopping services...
echo Closing backend and frontend windows...
taskkill /FI "WINDOWTITLE eq AI Stock Backend*" /T /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq AI Stock Frontend*" /T /F >nul 2>&1
timeout /t 3 /nobreak >nul
echo Services stopped.
echo.

echo [3/6] Pulling latest changes from remote...
git pull origin main
if errorlevel 1 (
    echo.
    echo Pull failed! Trying default branch...
    git pull
)
echo.

echo [4/6] Checking if requirements.txt changed...
git diff HEAD~1 requirements.txt >nul 2>&1
if not errorlevel 1 (
    echo requirements.txt changed, updating dependencies...
    echo This may take several minutes...
    python\python.exe -m pip install -r requirements.txt --target python\Lib\site-packages --no-cache-dir
)
echo.

echo [5/6] Syncing code to portable-build directories...
echo Copying backend files...
xcopy /E /I /Y backend portable-build\backend\ >nul 2>&1
echo Copying frontend files...
xcopy /E /I /Y frontend portable-build\frontend\ >nul 2>&1
echo Copying config files...
copy /Y .env.example portable-build\.env.example >nul 2>&1
copy /Y requirements.txt portable-build\requirements.txt >nul 2>&1
echo.

echo [6/6] Restarting services...
echo Starting backend and frontend...
start "AI Stock Backend" /D "%~dp0portable-build" start-backend.bat
timeout /t 5 /nobreak >nul
start "AI Stock Frontend" /D "%~dp0portable-build" start-frontend.bat
echo.

echo ============================================
echo Update Complete!
echo ============================================
echo.
echo Services are restarting...
echo Frontend: http://localhost:8501
echo Backend:  http://localhost:8000/docs
echo.
pause
