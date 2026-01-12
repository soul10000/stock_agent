@echo off
echo ============================================
echo Push Updates to Remote Repository
echo ============================================
echo.

cd /d C:\Users\Asus\AGYY\stock_agent

echo [1/5] Checking Git status...
git status
echo.

echo [2/5] Adding all changes...
git add .
echo.

echo [3/5] Committing changes...
set /p MESSAGE="Enter commit message (or press Enter for default): "
if "%MESSAGE%"=="" set MESSAGE=Update: code changes

git commit -m "%MESSAGE%"
echo.

echo [4/5] Pushing to remote...
git push
echo.

if errorlevel 1 (
    echo.
    echo Push failed! Trying with -u flag...
    git push -u origin main
)
echo.

echo ============================================
echo Update Complete!
echo ============================================
echo.
pause
