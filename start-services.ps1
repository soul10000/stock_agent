# AI Stock Agent - 启动服务脚本
# 使用方式: 以管理员身份运行 PowerShell

$ErrorActionPreference = "Stop"

# 颜色输出
function Write-ColorOutput($ForegroundColor) {
    $fc = $host.UI.RawUI.ForegroundColor
    $host.UI.RawUI.ForegroundColor = $ForegroundColor
    if ($args) { Write-Output $args }
    $host.UI.RawUI.ForegroundColor = $fc
}

function Write-Info { Write-ColorOutput Cyan "[INFO] $args" }
function Write-Success { Write-ColorOutput Green "[SUCCESS] $args" }
function Write-Warning { Write-ColorOutput Yellow "[WARNING] $args" }
function Write-Error { Write-ColorOutput Red "[ERROR] $args" }

Write-ColorOutput Cyan "
==============================================
   AI Stock Agent - 启动服务
==============================================
"

# 检查管理员权限
$currentUser = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($currentUser)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Error "请以管理员身份运行此脚本"
    pause
    exit 1
}

# 进入项目目录
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptPath

# 检查是否已有进程运行
Write-Info "检查现有进程..."
$existingBackend = Get-Process -Name "python" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -like "*uvicorn*backend.main*" }
$existingFrontend = Get-Process -Name "streamlit" -ErrorAction SilentlyContinue

if ($existingBackend) {
    Write-Warning "后端服务已在运行"
    $response = Read-Host "是否重启后端服务? (y/n)"
    if ($response -eq "y" -or $response -eq "Y") {
        Write-Info "停止现有后端服务..."
        Stop-Process -Name "python" -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 2
    }
}

if ($existingFrontend) {
    Write-Warning "前端服务已在运行"
    $response = Read-Host "是否重启前端服务? (y/n)"
    if ($response -eq "y" -or $response -eq "Y") {
        Write-Info "停止现有前端服务..."
        Stop-Process -Name "streamlit" -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 2
    }
}

# 清理旧日志
if (Test-Path "logs\backend.log") {
    Move-Item -Path "logs\backend.log" -Destination "logs\backend-old.log" -Force
}
if (Test-Path "logs\frontend.log") {
    Move-Item -Path "logs\frontend.log" -Destination "logs\frontend-old.log" -Force
}

# 启动后端
Write-Info "启动后端服务 (端口 8000)..."
$backendProcess = Start-Process -FilePath "python" -ArgumentList "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000" -PassThru -WindowStyle Normal

Write-Info "等待后端启动..."
Start-Sleep -Seconds 10

# 检查后端是否启动成功
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -TimeoutSec 5 -UseBasicParsing
    if ($response.StatusCode -eq 200) {
        Write-Success "后端服务启动成功！"
    }
    else {
        Write-Warning "后端响应异常，请检查日志: logs\backend.log"
    }
}
catch {
    Write-Error "后端启动失败，请检查日志: logs\backend.log"
    Write-Info "手动查看错误: type logs\backend-error.log"
    pause
    exit 1
}

# 启动前端
Write-Info "启动前端服务 (端口 8501)..."
$frontendProcess = Start-Process -FilePath "streamlit" -ArgumentList "run", "frontend/streamlit_app.py", "--server.address=0.0.0.0", "--server.port=8501" -PassThru -WindowStyle Normal

Start-Sleep -Seconds 5

Write-ColorOutput Green "
==============================================
   服务启动完成！
==============================================

访问地址:
  • 前端: http://localhost:8501
  • 后端: http://localhost:8000
  • API文档: http://localhost:8000/docs

服务已在前台运行，关闭窗口将停止服务。

如需后台运行，请使用 Windows 服务模式:
  .\install-python-service.ps1
"

# 获取服务器 IP
$ip = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object { $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.254.*" } | Select-Object -First 1 -ExpandProperty IPAddress)

if ($ip) {
    Write-Info "外网访问: http://$ip`:8501"
}

Write-Info "按 Ctrl+C 停止服务"

# 保持运行
try {
    while ($true) {
        Start-Sleep -Seconds 1

        # 检查进程是否还在运行
        $backendRunning = Get-Process -Id $backendProcess.Id -ErrorAction SilentlyContinue
        $frontendRunning = Get-Process -Id $frontendProcess.Id -ErrorAction SilentlyContinue

        if (-not $backendRunning) {
            Write-Warning "后端服务已停止"
            break
        }
        if (-not $frontendRunning) {
            Write-Warning "前端服务已停止"
            break
        }
    }
}
finally {
    Write-Info "正在停止服务..."
    Stop-Process -Id $backendProcess.Id -Force -ErrorAction SilentlyContinue
    Stop-Process -Id $frontendProcess.Id -Force -ErrorAction SilentlyContinue
    Write-Success "服务已停止"
}
