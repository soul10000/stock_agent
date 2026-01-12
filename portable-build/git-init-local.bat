@echo off
echo ============================================
echo Step 1: Initialize Git Repository (Local)
echo ============================================
echo.

cd /d C:\Users\Asus\AGYY\stock_agent

echo [1/6] Checking if Git is installed...
git --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Git is not installed!
    echo Please install Git from: https://git-scm.com/download/win
    pause
    exit /b 1
)
git --version
echo.

echo [2/6] Initializing Git repository...
if exist .git (
    echo Git repository already exists.
) else (
    git init
    echo Git repository initialized.
)
echo.

echo [3/6] Adding all files...
git add .
echo.

echo [4/6] Creating initial commit...
git commit -m "Initial commit: AI Stock Agent project"
echo.

echo [5/6] Checking for remote repository...
git remote -v
echo.

echo ============================================
echo Next Steps:
echo ============================================
echo.
echo 1. Create a repository on GitHub or Gitee:
echo    - GitHub: https://github.com/new
echo    - Gitee:  https://gitee.com/projects/new
echo.
echo 2. Add remote repository:
echo    git remote add origin https://github.com/YOUR_USERNAME/stock-agent.git
echo    or for Gitee:
echo    git remote add origin https://gitee.com/YOUR_USERNAME/stock-agent.git
echo.
echo 3. Push to remote:
echo    git push -u origin main
echo.
echo 4. If you get "main vs master" error:
echo    git branch -M main
echo    git push -u origin main
echo.
echo ============================================
pause
