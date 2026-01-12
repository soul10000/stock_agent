@echo off
cd /d C:\AGYY\stock_agent\portable-build

echo ============================================
echo Fixing Python Path Configuration
echo ============================================
echo.

echo [1] Finding pth file...
for %%f in (python\python*._pth) do (
    set PTHFILE=%%f
    echo Found: %%f
)

echo.
echo [2] Backing up original pth file...
copy "python\python310._pth" "python\python310._pth.bak" >nul

echo.
echo [3] Updating pth file to enable site-packages...
(
    echo python310.zip
    echo .
    echo import site
) > "python\python310._pth"

echo.
echo [4] Current pth file content:
type "python\python310._pth"

echo.
echo [5] Testing Python path...
python\python.exe -c "import sys; print('\nPython sys.path:'); [print('  ' + p) for p in sys.path]"

echo.
echo [6] Testing pip import...
python\python.exe -c "import pip; print('pip module found OK!')"

echo.
echo ============================================
echo Configuration Complete!
echo ============================================
echo.
pause
