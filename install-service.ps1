# ==============================================================================
# AI Stock Agent - Windows 服务安装脚本
# 将 Docker Compose 注册为 Windows 服务，实现开机自启
# 适用系统: Windows Server 2019/2022
# 使用方式: 以管理员身份运行 PowerShell
# ==============================================================================

$ErrorActionPreference = "Stop"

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

# 打印横幅
Write-ColorOutput Cyan "
==============================================
   AI Stock Agent - Windows 服务安装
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

# 配置变量
$serviceName = "AIStockAgent"
$serviceDisplayName = "AI Stock Agent Service"
$projectPath = (Get-Location).Path
$nssmPath = "$projectPath\nssm.exe"

# 下载 NSSM
Write-Info "检查 NSSM 安装状态..."

if (-not (Test-Path $nssmPath)) {
    Write-Info "下载 NSSM (Non-Sucking Service Manager)..."
    $nssmUrl = "https://nssm.cc/release/nssm-2.24.zip"
    $nssmZip = Join-Path $env:TEMP "nssm.zip"

    try {
        Invoke-WebRequest -Uri $nssmUrl -OutFile $nssmZip -UseBasicParsing
        Expand-Archive -Path $nssmZip -DestinationPath $env:TEMP -Force
        Copy-Item "$env:TEMP\nssm-2.24\nssm-2.24\win64\nssm.exe" -Destination $nssmPath
        Remove-Item $nssmZip -Force -Recurse -ErrorAction SilentlyContinue
        Remove-Item "$env:TEMP\nssm-2.24" -Force -Recurse -ErrorAction SilentlyContinue
        Write-Success "NSSM 下载完成"
    }
    catch {
        Write-Error "NSSM 下载失败: $_"
        Write-Info "请手动下载 NSSM: https://nssm.cc/download"
        pause
        exit 1
    }
}
else {
    Write-Info "NSSM 已存在"
}

# 检查服务是否已存在
Write-Info "检查服务状态..."
$existingService = Get-Service -Name $serviceName -ErrorAction SilentlyContinue

if ($existingService) {
    Write-Warning "服务 '$serviceName' 已存在"
    $response = Read-Host "是否要删除并重新创建? (y/n)"
    if ($response -eq "y" -or $response -eq "Y") {
        Write-Info "停止并删除现有服务..."
        Stop-Service -Name $serviceName -Force -ErrorAction SilentlyContinue
        Start-Process -FilePath $nssmPath -ArgumentList "remove `"$serviceName`" confirm" -Wait
        Write-Success "现有服务已删除"
    }
    else {
        Write-Info "保留现有服务，退出安装"
        pause
        exit 0
    }
}

# 创建启动脚本
Write-Info "创建服务启动脚本..."
$scriptPath = "$projectPath\start-service.ps1"
$scriptContent = @"
# AI Stock Agent 服务启动脚本
Set-Location '$projectPath'
docker-compose up -d
"@

Set-Content -Path $scriptPath -Value $scriptContent -Encoding UTF8
Write-Success "启动脚本已创建: $scriptPath"

# 创建停止脚本
Write-Info "创建服务停止脚本..."
$stopScriptPath = "$projectPath\stop-service.ps1"
$stopScriptContent = @"
# AI Stock Agent 服务停止脚本
Set-Location '$projectPath'
docker-compose down
"@

Set-Content -Path $stopScriptPath -Value $stopScriptContent -Encoding UTF8
Write-Success "停止脚本已创建: $stopScriptPath"

# 安装服务
Write-Info "安装 Windows 服务..."
try {
    # 使用 NSSM 安装服务
    $arguments = @(
        "install", $serviceName,
        "powershell.exe",
        "-ExecutionPolicy", "Bypass",
        "-File", "`"$scriptPath`""
    )

    $process = Start-Process -FilePath $nssmPath -ArgumentList $arguments -Wait -PassThru -NoNewWindow

    if ($process.ExitCode -eq 0) {
        Write-Success "服务安装成功"
    }
    else {
        Write-Error "服务安装失败，退出代码: $($process.ExitCode)"
        pause
        exit 1
    }
}
catch {
    Write-Error "服务安装失败: $_"
    pause
    exit 1
}

# 配置服务参数
Write-Info "配置服务参数..."

# 设置服务显示名称
& $nssmPath set $serviceName DisplayName $serviceDisplayName

# 设置服务描述
& $nssmPath set $serviceName Description "AI股票智能分析系统 - 后端服务"

# 设置服务启动类型为自动
& $nssmPath set $serviceName Start SERVICE_AUTO_START

# 配置服务重启策略
& $nssmPath set $serviceName AppThrottle 1500
& $nssmPath set $serviceName AppRestartDelay 10000
& $nssmPath set $serviceName AppExit Default Restart
& $nssmPath set $serviceName AppRestart Delay 10000

# 配置日志
& $nssmPath set $serviceName AppStdout "$projectPath\logs\service-out.log"
& $nssmPath set $serviceName AppStderr "$projectPath\logs\service-err.log"
& $nssmPath set $serviceName AppRotateFiles 1
& $nssmPath set $serviceName AppRotateBytes 1048576

Write-Success "服务参数配置完成"

# 启动服务
Write-Info "启动服务..."
try {
    Start-Service -Name $serviceName
    Start-Sleep -Seconds 5

    $service = Get-Service -Name $serviceName
    if ($service.Status -eq "Running") {
        Write-Success "服务启动成功"
    }
    else {
        Write-Warning "服务可能未正常启动，状态: $($service.Status)"
    }
}
catch {
    Write-Error "服务启动失败: $_"
}

# 显示服务信息
Write-ColorOutput Green "
==============================================
   Windows 服务安装完成！
==============================================

服务信息:
  • 服务名称: $serviceName
  • 显示名称: $serviceDisplayName
  • 启动类型: 自动
  • 当前状态: $((Get-Service -Name $serviceName).Status)

常用命令:
  • 查看服务状态: Get-Service `"$serviceName`"
  • 启动服务: Start-Service `"$serviceName`"
  • 停止服务: Stop-Service `"$serviceName`"
  • 重启服务: Restart-Service `"$serviceName`"
  • 查看服务日志: Get-Content `"$projectPath\logs\service-out.log`"

卸载服务:
  • 停止服务: Stop-Service `"$serviceName`"
  • 删除服务: nssm remove `"$serviceName`" confirm

注意事项:
  • 服务会在系统启动时自动启动
  • 确保 Docker Desktop 已设置为开机自启
  • 如需调试，查看日志文件: $projectPath\logs\
"

Write-Success "Windows 服务配置完成！"

# 询问是否立即启动 Docker 容器
Write-Info ""
$response = Read-Host "是否立即启动 Docker 容器? (y/n)"
if ($response -eq "y" -or $response -eq "Y") {
    Write-Info "启动 Docker 容器..."
    docker-compose up -d
    Write-Success "Docker 容器已启动"
}

pause
