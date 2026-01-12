# ==============================================================================
# AI Stock Agent - Portable Deployment Package Builder
# ==============================================================================

# Create log file
$logFile = "build-log-$(Get-Date -Format 'yyyyMMdd-HHmmss').txt"
Start-Transcript -Path $logFile -Force

try {
    Write-Host "=============================================="
    Write-Host "   AI Stock Agent - Build Started"
    Write-Host "=============================================="
    Write-Host "Log file: $logFile"
    Write-Host ""

    # Get project directory
    $projectRoot = (Get-Location).Path
    $outputDir = Join-Path $projectRoot "portable-build"
    $pythonVersion = "3.10.11"
    $pythonEmbedUrl = "https://www.python.org/ftp/python/$pythonVersion/python-$pythonVersion-embed-amd64.zip"

    Write-Host "Project directory: $projectRoot"
    Write-Host "Output directory: $outputDir"
    Write-Host ""

    # Create output directory
    if (Test-Path $outputDir) {
        Write-Host "Removing existing build directory..."
        Remove-Item -Path $outputDir -Recurse -Force
    }
    New-Item -ItemType Directory -Path $outputDir -Force | Out-Null
    New-Item -ItemType Directory -Path "$outputDir\python" -Force | Out-Null

    # ============================================
    # Step 1: Download Python Embedded
    # ============================================
    Write-Host ""
    Write-Host "=========================================="
    Write-Host "Step 1: Download Python Embedded"
    Write-Host "=========================================="

    $pythonZip = "$outputDir\python-embed.zip"

    if (-not (Test-Path $pythonZip)) {
        Write-Host "Downloading Python Embedded..."
        Write-Host "This may take a few minutes..."

        $ProgressPreference = 'SilentlyContinue'
        Invoke-WebRequest -Uri $pythonEmbedUrl -OutFile $pythonZip -UseBasicParsing
        $ProgressPreference = 'Continue'
        Write-Host "Download completed"
    }
    else {
        Write-Host "Python Embedded already downloaded"
    }

    # Extract Python
    Write-Host "Extracting Python..."
    Expand-Archive -Path $pythonZip -DestinationPath "$outputDir\python" -Force
    Write-Host "Python extracted"

    # Verify python.exe exists
    $pythonExe = "$outputDir\python\python.exe"
    if (-not (Test-Path $pythonExe)) {
        throw "python.exe not found at: $pythonExe"
    }
    Write-Host "python.exe verified"

    # Modify python3xx._pth file
    Write-Host "Configuring Python paths..."
    $pthFile = Get-ChildItem -Path "$outputDir\python" -Filter "python*._pth" | Select-Object -First 1
    if ($pthFile) {
        $pthContent = Get-Content $pthFile.FullName -Raw
        $pthContent = $pthContent -replace "#import site", "import site"
        Set-Content -Path $pthFile.FullName -Value $pthContent -Encoding UTF8 -NoNewline
        Write-Host "Python paths configured"
    }

    # ============================================
    # Step 2: Install Python Dependencies
    # ============================================
    Write-Host ""
    Write-Host "=========================================="
    Write-Host "Step 2: Install Python Dependencies"
    Write-Host "=========================================="

    # Test python first
    Write-Host "Testing Python..."
    & $pythonExe --version
    Write-Host "Python test OK"

    # Download get-pip.py
    Write-Host "Downloading get-pip.py..."
    $getPipUrl = "https://bootstrap.pypa.io/get-pip.py"
    $getPipFile = "$outputDir\get-pip.py"
    Invoke-WebRequest -Uri $getPipUrl -OutFile $getPipFile -UseBasicParsing
    Write-Host "get-pip.py downloaded"

    # Install pip
    Write-Host "Installing pip..."
    & $pythonExe $getPipFile --target "$outputDir\python\Lib\site-packages"
    Write-Host "pip installation completed"

    # Create site-packages directory
    $sitePackages = "$outputDir\python\Lib\site-packages"
    if (-not (Test-Path $sitePackages)) {
        New-Item -ItemType Directory -Path $sitePackages -Force | Out-Null
    }

    # Check requirements.txt
    if (-not (Test-Path "requirements.txt")) {
        throw "requirements.txt not found in current directory!"
    }

    # Read requirements
    Write-Host "Reading requirements.txt..."
    $requirements = Get-Content "requirements.txt" | Where-Object { $_ -notmatch "^#" -and $_.Trim() -ne "" -and $_ -notmatch "^-" }
    Write-Host "Found $($requirements.Count) packages to install"

    # Install each requirement
    Write-Host ""
    Write-Host "Installing dependencies (this will take 10-20 minutes)..."
    Write-Host ""

    foreach ($req in $requirements) {
        Write-Host "Installing: $req..."

        & $pythonExe -m pip install $req --target "$sitePackages" --quiet

        if ($LASTEXITCODE -eq 0) {
            Write-Host "  OK: $req"
        }
        else {
            Write-Host "  FAILED: $req, trying mirror..."
            & $pythonExe -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple $req --target "$sitePackages" --quiet
            if ($LASTEXITCODE -eq 0) {
                Write-Host "  OK: $req (from mirror)"
            }
            else {
                Write-Host "  SKIPPED: $req"
            }
        }
    }

    Write-Host ""
    Write-Host "Dependencies installation completed"

    # ============================================
    # Step 3: Copy Project Files
    # ============================================
    Write-Host ""
    Write-Host "=========================================="
    Write-Host "Step 3: Copy Project Files"
    Write-Host "=========================================="

    Write-Host "Copying backend files..."
    Copy-Item -Path "backend" -Destination "$outputDir\" -Recurse -Force

    Write-Host "Copying frontend files..."
    Copy-Item -Path "frontend" -Destination "$outputDir\" -Recurse -Force

    Write-Host "Copying config files..."
    Copy-Item -Path ".env.example" -Destination "$outputDir\.env.example" -Force
    Copy-Item -Path "requirements.txt" -Destination "$outputDir\requirements.txt" -Force

    # Create necessary directories
    Write-Host "Creating data directories..."
    New-Item -ItemType Directory -Path "$outputDir\data" -Force | Out-Null
    New-Item -ItemType Directory -Path "$outputDir\uploads" -Force | Out-Null
    New-Item -ItemType Directory -Path "$outputDir\logs" -Force | Out-Null
    New-Item -ItemType Directory -Path "$outputDir\data\chroma_db" -Force | Out-Null

    # ============================================
    # Step 4: Create Startup Scripts
    # ============================================
    Write-Host ""
    Write-Host "=========================================="
    Write-Host "Step 4: Create Startup Scripts"
    Write-Host "=========================================="

    $launcherScript = @'
@echo off
chcp 65001 >nul
title AI Stock Agent

echo ============================================
echo    AI Stock Agent - Starting...
echo ============================================
echo.

if not exist ".env" (
    echo [WARNING] .env file not found, creating...
    copy .env.example .env >nul
    echo.
    echo ============================================
    echo    IMPORTANT: Configure API Key
    echo ============================================
    echo.
    echo Please edit .env file and enter your DASHSCOPE_API_KEY
    echo.
    notepad .env
    echo.
    echo After configuration, run this script again
    pause
    exit /b 1
)

echo [1/2] Starting backend service...
start "AI Stock Agent - Backend" /min python\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
timeout /t 10 /nobreak >nul

echo [2/2] Starting frontend service...
start "AI Stock Agent - Frontend" python\python.exe -m streamlit run frontend/streamlit_app.py --server.address=0.0.0.0 --server.port=8501

timeout /t 5 /nobreak >nul

echo.
echo ============================================
echo    Services Started!
echo ============================================
echo.
echo Access URLs:
echo   Frontend: http://localhost:8501
echo   Backend:  http://localhost:8000
echo   API Docs: http://localhost:8000/docs
echo.
echo Press any key to open browser...
pause >nul

start http://localhost:8501

echo.
echo Services running in background
echo Closing this window will NOT stop services
echo.
echo To stop services, run: stop.bat
pause
'@

    Set-Content -Path "$outputDir\start.bat" -Value $launcherScript -Encoding ASCII
    Write-Host "Created: start.bat"

    $stopScript = @'
@echo off
chcp 65001 >nul
title AI Stock Agent - Stop Services

echo ============================================
echo    Stop AI Stock Agent Services
echo ============================================
echo.

echo Stopping backend service...
taskkill /FI "WINDOWTITLE eq AI Stock Agent - Backend*" /F >nul 2>&1

echo Stopping frontend service...
taskkill /FI "WINDOWTITLE eq AI Stock Agent - Frontend*" /F >nul 2>&1

echo Cleaning up Python processes...
taskkill /IM python.exe /F >nul 2>&1

echo.
echo ============================================
echo    All Services Stopped
echo ============================================
echo.
pause
'@

    Set-Content -Path "$outputDir\stop.bat" -Value $stopScript -Encoding ASCII
    Write-Host "Created: stop.bat"

    # ============================================
    # Step 5: Create README
    # ============================================
    Write-Host ""
    Write-Host "=========================================="
    Write-Host "Step 5: Create Documentation"
    Write-Host "=========================================="

    $readmeContent = @'
# AI Stock Agent - Portable Deployment Package

## Quick Start

1. Extract to any directory
2. Edit .env file with your API key
3. Double-click start.bat
4. Open browser: http://localhost:8501

## Files

start.bat  - Start services
stop.bat   - Stop services
python/    - Python runtime (included)
backend/   - Backend code
frontend/  - Frontend code

## Requirements

Windows 7+ (supports Windows Server 2012+)
4GB RAM recommended
2GB free disk space

## Get API Key

Visit: https://dashscope.aliyun.com/
'@

    Set-Content -Path "$outputDir\README.txt" -Value $readmeContent -Encoding UTF8
    Write-Host "Created: README.txt"

    # ============================================
    # Step 6: Package
    # ============================================
    Write-Host ""
    Write-Host "=========================================="
    Write-Host "Step 6: Create Package"
    Write-Host "=========================================="

    $timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
    $zipFileName = "AI-Stock-Agent-Portable-$timestamp.zip"
    $zipPath = Join-Path $projectRoot $zipFileName

    Write-Host "Packaging (this may take a few minutes)..."
    Compress-Archive -Path "$outputDir\*" -DestinationPath $zipPath -Force

    $fileSize = [math]::Round(((Get-Item $zipPath).Length / 1MB), 2)
    Write-Host "Package created: $zipFileName ($fileSize MB)"

    # ============================================
    # Complete
    # ============================================
    Write-Host ""
    Write-Host "=============================================="
    Write-Host "   Build Complete!"
    Write-Host "=============================================="
    Write-Host ""
    Write-Host "Output file: $zipPath"
    Write-Host ""

    # Cleanup
    Remove-Item -Path "$outputDir\python-embed.zip" -Force -ErrorAction SilentlyContinue
    Remove-Item -Path "$outputDir\get-pip.py" -Force -ErrorAction SilentlyContinue

}
catch {
    Write-Host ""
    Write-Host "ERROR: $_" -ForegroundColor Red
    Write-Host $_.ScriptStackTrace -ForegroundColor Red
}
finally {
    Stop-Transcript
    Write-Host ""
    Write-Host "Log saved to: $logFile"
    Read-Host "Press Enter to exit"
}
