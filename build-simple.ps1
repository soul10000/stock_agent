# Fixed build script - Step by Step
$ErrorActionPreference = "Continue"

Write-Host "========================================"
Write-Host "  AI Stock Agent - Build Script"
Write-Host "========================================"
Write-Host ""

# Step 1: Setup directories
Write-Host "[Step 1/6] Creating directories..."
$projectRoot = (Get-Location).Path
$outputDir = Join-Path $projectRoot "portable-build"

if (Test-Path $outputDir) { Remove-Item -Path $outputDir -Recurse -Force }
New-Item -ItemType Directory -Path $outputDir -Force | Out-Null
New-Item -ItemType Directory -Path "$outputDir\python" -Force | Out-Null
Write-Host "Done."
Write-Host ""

# Step 2: Download Python
Write-Host "[Step 2/6] Downloading Python Embedded..."
$pythonZip = "$outputDir\python-embed.zip"
$pythonEmbedUrl = "https://www.python.org/ftp/python/3.10.11/python-3.10.11-embed-amd64.zip"

try {
    $ProgressPreference = 'SilentlyContinue'
    Invoke-WebRequest -Uri $pythonEmbedUrl -OutFile $pythonZip -UseBasicParsing
    $ProgressPreference = 'Continue'
    Write-Host "Download complete."
}
catch {
    Write-Host "Download failed: $_" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}
Write-Host ""

# Step 3: Extract Python
Write-Host "[Step 3/6] Extracting Python..."
try {
    Expand-Archive -Path $pythonZip -DestinationPath "$outputDir\python" -Force
    Write-Host "Extraction complete."
}
catch {
    Write-Host "Extraction failed: $_" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

# Verify python.exe
$pythonExe = "$outputDir\python\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-Host "ERROR: python.exe not found!" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}
Write-Host "python.exe verified."
Write-Host ""

# Step 4: Configure Python - SKIP modifying pth file, we'll use PYTHONPATH instead
Write-Host "[Step 4/6] Configuring Python..."
Write-Host "Skipping pth file modification (will use PYTHONPATH in scripts)"
Write-Host ""

# Step 5: Copy project files
Write-Host "[Step 5/6] Copying project files..."

if (Test-Path "backend") {
    Copy-Item -Path "backend" -Destination "$outputDir\" -Recurse -Force
    Write-Host "  - backend copied"
}
else {
    Write-Host "  WARNING: backend not found!" -ForegroundColor Yellow
}

if (Test-Path "frontend") {
    Copy-Item -Path "frontend" -Destination "$outputDir\" -Recurse -Force
    Write-Host "  - frontend copied"
}
else {
    Write-Host "  WARNING: frontend not found!" -ForegroundColor Yellow
}

if (Test-Path ".env.example") {
    Copy-Item -Path ".env.example" -Destination "$outputDir\.env.example" -Force
    Write-Host "  - .env.example copied"
}

Copy-Item -Path "requirements.txt" -Destination "$outputDir\requirements.txt" -Force

# Create directories
New-Item -ItemType Directory -Path "$outputDir\data" -Force | Out-Null
New-Item -ItemType Directory -Path "$outputDir\uploads" -Force | Out-Null
New-Item -ItemType Directory -Path "$outputDir\logs" -Force | Out-Null
New-Item -ItemType Directory -Path "$outputDir\python\Lib\site-packages" -Force | Out-Null

Write-Host "Done."
Write-Host ""

# Step 6: Create scripts with PYTHONPATH
Write-Host "[Step 6/6] Creating startup scripts..."

$startBat = @'
@echo off
set PYTHONPATH=%~dp0python\Lib\site-packages;%~dp0python\Lib
set PYTHONHOME=%~dp0python
title AI Stock Agent

echo Starting AI Stock Agent...
echo.

if not exist ".env" (
    copy .env.example .env >nul
    echo IMPORTANT: Edit .env file with your API key!
    notepad .env
    pause
    exit /b 1
)

echo Starting backend...
start "AI Stock Agent - Backend" /min python\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
timeout /t 10 /nobreak >nul

echo Starting frontend...
start "AI Stock Agent - Frontend" python\python.exe -m streamlit run frontend/streamlit_app.py --server.address=0.0.0.0 --server.port=8501

timeout /t 5 /nobreak >nul
echo.
echo Services started!
echo Frontend: http://localhost:8501
echo Backend:  http://localhost:8000/docs
pause
'@

Set-Content -Path "$outputDir\start.bat" -Value $startBat -Encoding ASCII

$stopBat = @'
@echo off
echo Stopping services...
taskkill /FI "WINDOWTITLE eq AI Stock Agent*" /F >nul 2>&1
taskkill /IM python.exe /F >nul 2>&1
echo Done.
pause
'@

Set-Content -Path "$outputDir\stop.bat" -Value $stopBat -Encoding ASCII

Write-Host "Scripts created."
Write-Host ""

# Summary
Write-Host "========================================"
Write-Host "  Build Complete!"
Write-Host "========================================"
Write-Host ""
Write-Host "Output directory: $outputDir"
Write-Host ""

Read-Host "Press Enter to install dependencies"

# Install dependencies
Write-Host ""
Write-Host "Installing dependencies (this will take 10-20 minutes)..."
Write-Host ""

$sitePackages = "$outputDir\python\Lib\site-packages"
$pythonPath = Join-Path $outputDir "python\Lib\site-packages"
$pythonLib = Join-Path $outputDir "python\Lib"
$env:PYTHONPATH = "$pythonPath;$pythonLib"
$env:PYTHONHOME = Join-Path $outputDir "python"

& $pythonExe -m pip install --upgrade pip --target $sitePackages --quiet

$requirements = Get-Content "requirements.txt" | Where-Object { $_ -notmatch "^#" -and $_.Trim() -ne "" }

foreach ($req in $requirements) {
    Write-Host "Installing: $req..."
    & $pythonExe -m pip install $req --target $sitePackages --quiet

    if ($LASTEXITCODE -ne 0) {
        Write-Host "  Trying mirror..." -ForegroundColor Yellow
        & $pythonExe -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple $req --target $sitePackages --quiet
    }

    if ($LASTEXITCODE -eq 0) {
        Write-Host "  OK" -ForegroundColor Green
    }
    else {
        Write-Host "  SKIPPED" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "========================================"
Write-Host "  All Done!"
Write-Host "========================================"
Write-Host ""
Write-Host "Package location: $outputDir"
Write-Host ""

# Create final ZIP
$response = Read-Host "Create ZIP package? (y/n)"
if ($response -eq "y" -or $response -eq "Y") {
    Write-Host "Creating ZIP..."
    $timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
    $zipFileName = "AI-Stock-Agent-Portable-$timestamp.zip"
    Compress-Archive -Path "$outputDir\*" -DestinationPath "$projectRoot\$zipFileName" -Force
    $fileSize = [math]::Round(((Get-Item "$projectRoot\$zipFileName").Length / 1MB), 2)
    Write-Host "Package created: $zipFileName ($fileSize MB)"
}

Write-Host ""
Read-Host "Press Enter to exit"
