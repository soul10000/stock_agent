@echo off
echo ============================================
echo Step 2: Clone Repository on Server
echo ============================================
echo.

cd /d C:\

echo [1/5] Checking if Git is installed...
git --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Git is not installed!
    echo Please install Git from: https://git-scm.com/download/win
    pause
    exit /b 1
)
git --version
echo.

echo [2/5] Stopping any existing services...
taskkill /FI "WINDOWTITLE eq AI Stock*" /T /F >nul 2>&1
timeout /t 2 /nobreak >nul
echo.

echo [3/5] Backing up current portable-build...
if exist C:\AGYY\stock_agent\portable-build (
    set BACKUP_DIR=C:\AGYY\backup_%date:~0,4%%date:~5,2%%date:~8,2%_%time:~0,2%%time:~3,2%%time:~6,2%
    set BACKUP_DIR=%BACKUP_DIR: =0%
    echo Backing up to: %BACKUP_DIR%
    mkdir %BACKUP_DIR%
    xcopy /E /I /Y C:\AGYY\stock_agent\portable-build %BACKUP_DIR%\portable-build
    echo Backup complete.
)
echo.

echo [4/5] Please provide your repository URL:
echo.
echo Examples:
echo   GitHub:   https://github.com/YOUR_USERNAME/stock-agent.git
echo   Gitee:    https://gitee.com/YOUR_USERNAME/stock-agent.git
echo.
set /p REPO_URL="Enter repository URL: "
echo.

echo Cloning repository...
git clone "%REPO_URL%" C:\AGYY\stock_agent-temp
if errorlevel 1 (
    echo.
    echo Clone failed! Please check the URL and try again.
    pause
    exit /b 1
)
echo Clone successful!
echo.

echo [5/5] Restoring Python environment...
echo Copying Python from backup to new clone...
if exist "%BACKUP_DIR%\portable-build\python" (
    xcopy /E /I /Y "%BACKUP_DIR%\portable-build\python" C:\AGYY\stock_agent-temp\python
    echo Python environment restored.
) else (
    echo WARNING: No backup found. You need to reinstall dependencies.
    echo Please run install-deps.bat in the portable-build directory.
)
echo.

echo Restoring .env file...
if exist C:\AGYY\stock_agent\portable-build\.env (
    copy /Y C:\AGYY\stock_agent\portable-build\.env C:\AGYY\stock_agent-temp\portable-build\.env
    echo .env file restored.
) else (
    echo WARNING: .env not found. Please configure it manually.
)
echo.

echo Cleaning up...
move /Y C:\AGYY\stock_agent C:\AGYY\stock_agent.old >nul 2>&1
move /Y C:\AGYY\stock_agent-temp C:\AGYY\stock_agent
echo.

echo ============================================
echo Git Repository Setup Complete!
echo ============================================
echo.
echo Next steps:
echo 1. Verify .env file is configured
echo 2. Run: C:\AGYY\stock_agent\start.bat
echo 3. For future updates, run: update-from-git.bat
echo.
pause
