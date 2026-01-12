# ==============================================================================
# AI Stock Agent - Windows Server 一键部署脚本
# 适用系统: Windows Server 2019/2022
# 使用方式: 以管理员身份运行 PowerShell，然后执行 .\deploy-windows.ps1
# ==============================================================================

# 设置错误处理
$ErrorActionPreference = "Stop"

# 颜色输出函数
function Write-ColorOutput($ForegroundColor) {
    $fc = $host.UI.RawUI.ForegroundColor
    $host.UI.RawUI.ForegroundColor = $ForegroundColor
    if ($args) {
        Write-Output $args
    }
    $host.UI.RawUI.ForegroundColor = $fc
}

function Write-Info { Write-ColorOutput Cyan "[INFO] $args" }
function Write-Success { Write-ColorOutput Green "[SUCCESS] $args" }
function Write-Warning { Write-ColorOutput Yellow "[WARNING] $args" }
function Write-Error { Write-ColorOutput Red "[ERROR] $args" }

# 打印横幅
function Print-Banner {
    Write-ColorOutput Cyan "
==============================================
   AI Stock Agent - Windows Server 部署脚本
==============================================
"
}

# 检查管理员权限
function Test-Administrator {
    $currentUser = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($currentUser)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

# 安装 Docker Desktop
function Install-DockerDesktop {
    Write-Info "检查 Docker Desktop 安装状态..."

    $dockerPath = "C:\Program Files\Docker\Docker\Docker Desktop.exe"
    if (Test-Path $dockerPath) {
        $version = & docker --version 2>$null
        Write-Success "Docker Desktop 已安装: $version"
        return
    }

    Write-Info "Docker Desktop 未安装，开始下载安装程序..."

    # 创建临时目录
    $tempDir = Join-Path $env:TEMP "DockerInstall"
    New-Item -ItemType Directory -Path $tempDir -Force | Out-Null

    # 下载 Docker Desktop
    $dockerUrl = "https://desktop.docker.com/win/main/amd64/Docker%20Desktop%20Installer.exe"
    $installerPath = Join-Path $tempDir "DockerDesktopInstaller.exe"

    Write-Info "正在下载 Docker Desktop..."
    try {
        Invoke-WebRequest -Uri $dockerUrl -OutFile $installerPath -UseBasicParsing
        Write-Success "下载完成"
    }
    catch {
        Write-Error "下载失败，请手动下载: $dockerUrl"
        Write-Info "或者使用 Chocolatey 安装: choco install docker-desktop"
        return
    }

    Write-Info "开始安装 Docker Desktop..."
    Start-Process -FilePath $installerPath -ArgumentList "install --quiet" -Wait

    # 启动 Docker Desktop
    Write-Info "启动 Docker Desktop..."
    Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"

    Write-Warning "等待 Docker Desktop 启动（可能需要 1-2 分钟）..."
    Start-Sleep -Seconds 30

    # 验证安装
    $maxAttempts = 10
    $attempt = 0
    while ($attempt -lt $maxAttempts) {
        try {
            & docker version 2>$null | Out-Null
            Write-Success "Docker Desktop 安装完成并已启动"
            break
        }
        catch {
            $attempt++
            Write-Info "等待 Docker 启动... ($attempt/$maxAttempts)"
            Start-Sleep -Seconds 10
        }
    }

    # 清理临时文件
    Remove-Item -Path $tempDir -Recurse -Force -ErrorAction SilentlyContinue
}

# 配置 Windows 防火墙
function Configure-Firewall {
    Write-Info "配置 Windows 防火墙..."

    $ports = @(80, 443, 8000, 8501)
    foreach ($port in $ports) {
        try {
            & netsh advfirewall firewall add rule `
                name="AI Stock Agent - Port $port" `
                dir=in action=allow protocol=TCP localport=$port | Out-Null
            Write-Success "已开放端口: $port"
        }
        catch {
            Write-Warning "配置端口 $port 失败: $_"
        }
    }
}

# 创建必要的目录
function Create-Directories {
    Write-Info "创建必要的目录..."

    $directories = @("data", "uploads", "logs", "nginx\ssl", "nginx\logs")
    foreach ($dir in $directories) {
        if (-not (Test-Path $dir)) {
            New-Item -ItemType Directory -Path $dir -Force | Out-Null
            Write-Success "已创建目录: $dir"
        }
    }
}

# 配置环境变量
function Configure-Environment {
    Write-Info "配置环境变量..."

    if (-not (Test-Path .env)) {
        if (Test-Path .env.example) {
            Copy-Item .env.example .env
            Write-Success "已创建 .env 文件（从 .env.example 复制）"
            Write-Warning "请编辑 .env 文件，填入你的 API 密钥和配置"
            Write-Info "使用记事本编辑: notepad .env"
        }
        else {
            Write-Error ".env.example 文件不存在"
        }
    }
    else {
        Write-Info ".env 文件已存在"
    }
}

# 启动服务
function Start-Services {
    Write-Info "构建并启动服务..."

    # 检查 docker-compose
    try {
        & docker-compose version 2>$null
    }
    catch {
        Write-Error "docker-compose 未安装或未在 PATH 中"
        Write-Info "请确保 Docker Desktop 已正确安装"
        return
    }

    # 构建镜像
    Write-Info "正在构建 Docker 镜像（首次运行可能需要 10-20 分钟）..."
    & docker-compose build --no-cache

    # 启动服务
    Write-Info "启动服务..."
    & docker-compose up -d

    # 等待服务启动
    Write-Info "等待服务启动..."
    Start-Sleep -Seconds 10

    # 检查服务状态
    Write-Info "服务状态:"
    & docker-compose ps
}

# 获取服务器 IP
function Get-ServerIP {
    try {
        $ip = (Get-NetIPAddress -AddressFamily IPv4 -InterfaceAlias "以太网","Ethernet","本地连接","Local Area Connection" -ErrorAction SilentlyContinue | `
               Where-Object { $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.254.*" | `
               Select-Object -First 1 -ExpandProperty IPAddress)
        if (-not $ip) {
            $ip = (Resolve-DnsName -Name $env:COMPUTERNAME -ErrorAction SilentlyContinue | `
                   Where-Object { $_.Type -eq "A" } | `
                   Select-Object -First 1 -ExpandProperty IPAddress)
        }
        return $ip
    }
    catch {
        return "你的服务器IP"
    }
}

# 显示部署信息
function Show-DeploymentInfo {
    $serverIP = Get-ServerIP

    Write-ColorOutput Green "
==============================================
   部署完成！
==============================================

服务访问地址:
  • 前端界面: http://$serverIP
  • 后端API:  http://$serverIP:8000
  • API文档:  http://$serverIP:8000/docs

常用命令:
  • 查看日志: docker-compose logs -f
  • 停止服务: docker-compose down
  • 重启服务: docker-compose restart
  • 查看状态: docker-compose ps

域名配置:
  1. 将域名 A 记录指向服务器 IP
  2. 编辑 nginx\conf.d\ai-stock.conf，修改 server_name
  3. 重启: docker-compose restart nginx

注意事项:
  • 确保 Docker Desktop 正在运行
  • 首次运行需要编辑 .env 文件填入 API 密钥
  • 如需 HTTPS，请配置 SSL 证书

配置 API 密钥:
  notepad .env
"
}

# 主函数
function Main {
    Print-Banner

    # 检查管理员权限
    if (-not (Test-Administrator)) {
        Write-Error "请以管理员身份运行此脚本"
        Write-Info "右键点击 PowerShell，选择'以管理员身份运行'"
        pause
        exit 1
    }

    # 检查 Docker
    Install-DockerDesktop

    # 配置防火墙
    Configure-Firewall

    # 创建目录
    Create-Directories

    # 配置环境变量
    Configure-Environment

    # 启动服务
    Start-Services

    # 显示信息
    Show-DeploymentInfo

    Write-Success "部署完成！"
    pause
}

# 运行主函数
Main
