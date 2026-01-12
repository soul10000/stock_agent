# AI Stock Agent - 停止服务脚本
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
   AI Stock Agent - 停止服务
==============================================
"

# 进入项目目录
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptPath

# 停止后端服务
Write-Info "停止后端服务..."
$backendProcesses = Get-Process -Name "python" -ErrorAction SilentlyContinue | Where-Object {
    try {
        $_.CommandLine -like "*uvicorn*"
    }
    catch {
        $false
    }
}

if ($backendProcesses) {
    foreach ($process in $backendProcesses) {
        try {
            Stop-Process -Id $process.Id -Force
            Write-Success "已停止后端进程 (PID: $($process.Id))"
        }
        catch {
            Write-Warning "无法停止进程 $($process.Id): $_"
        }
    }
}
else {
    Write-Info "未发现运行中的后端服务"
}

# 停止前端服务
Write-Info "停止前端服务..."
$frontendProcesses = Get-Process -Name "streamlit" -ErrorAction SilentlyContinue

if ($frontendProcesses) {
    foreach ($process in $frontendProcesses) {
        try {
            Stop-Process -Id $process.Id -Force
            Write-Success "已停止前端进程 (PID: $($process.Id))"
        }
        catch {
            Write-Warning "无法停止进程 $($process.Id): $_"
        }
    }
}
else {
    Write-Info "未发现运行中的前端服务"
}

# 停止所有 uvicorn 进程
Write-Info "清理残留的 uvicorn 进程..."
try {
    Get-Process -Name "uvicorn" -ErrorAction SilentlyContinue | Stop-Process -Force
}
catch {
    # 忽略错误
}

Write-Success "所有服务已停止"

# 显示服务状态
Write-Info ""
Write-Info "当前服务状态:"
$pythonProcesses = Get-Process -Name "python" -ErrorAction SilentlyContinue
$streamlitProcesses = Get-Process -Name "streamlit" -ErrorAction SilentlyContinue

if (-not $pythonProcesses -and -not $streamlitProcesses) {
    Write-Success "没有相关进程在运行"
}
else {
    if ($pythonProcesses) {
        Write-Warning "还有 Python 进程在运行"
    }
    if ($streamlitProcesses) {
        Write-Warning "还有 Streamlit 进程在运行"
    }
}

pause
