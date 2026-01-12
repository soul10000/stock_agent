# ==============================================================================
# AI Stock Agent - Windows Server Python 直接部署脚本
# 适用系统: Windows Server 2019/2022 (无需 Docker)
# 使用方式: 以管理员身份运行 PowerShell
# ==============================================================================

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

# 打印横幅
Write-ColorOutput Cyan "
==============================================
   AI Stock Agent - Python 直接部署
   (适用于 Windows Server 2019)
==============================================
"

# 检查管理员权限
$currentUser = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($currentUser)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Error "请以管理员身份运行此脚本"
    Write-Info "右键点击 PowerShell，选择'以管理员身份运行'"
    pause
    exit 1
}

# 获取脚本所在目录
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptPath
$projectRoot = (Get-Location).Path

Write-Info "项目目录: $projectRoot"

# ============================================
# 第一步：安装 Python
# ============================================
Write-Info ""
Write-ColorOutput Yellow "=========================================="
Write-ColorOutput Yellow "第一步：检查 Python 安装"
Write-ColorOutput Yellow "=========================================="

$pythonInstalled = $false
$pythonVersion = $null

try {
    $pythonVersion = python --version 2>&1
    if ($LASTEXITCODE -eq 0) {
        $pythonInstalled = $true
        Write-Success "Python 已安装: $pythonVersion"

        # 检查版本是否 >= 3.8
        $versionNumber = $pythonVersion.Split(" ")[1]
        $major = [int]$versionNumber.Split(".")[0]
        $minor = [int]$versionNumber.Split(".")[1]

        if ($major -lt 3 -or ($major -eq 3 -and $minor -lt 8)) {
            Write-Warning "Python 版本过低，建议安装 Python 3.10 或更高版本"
            $pythonInstalled = $false
        }
    }
}
catch {
    Write-Warning "Python 未安装"
}

if (-not $pythonInstalled) {
    Write-Info "需要安装 Python 3.10..."
    Write-Info "请按以下步骤操作："
    Write-Info ""
    Write-Info "1. 下载 Python 3.10:"
    Write-ColorOutput White "   https://www.python.org/ftp/python/3.10.11/python-3.10.11-amd64.exe"
    Write-Info ""
    Write-Info "2. 运行安装程序，务必勾选："
    Write-ColorOutput White "   ☑ Add Python to PATH"
    Write-ColorOutput White "   ☑ Install for all users"
    Write-Info ""
    Write-Info "3. 安装完成后重新运行此脚本"
    pause
    exit 1
}

# ============================================
# 第二步：安装 Python 依赖
# ============================================
Write-Info ""
Write-ColorOutput Yellow "=========================================="
Write-ColorOutput Yellow "第二步：安装 Python 依赖"
Write-ColorOutput Yellow "=========================================="

Write-Info "升级 pip..."
python -m pip install --upgrade pip --quiet

Write-Info "检查 requirements.txt..."
if (Test-Path "requirements.txt") {
    Write-Info "安装依赖包（这可能需要 5-15 分钟）..."

    # 使用清华镜像加速
    python -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt --quiet

    if ($LASTEXITCODE -eq 0) {
        Write-Success "依赖安装完成"
    }
    else {
        Write-Error "依赖安装失败，尝试使用默认源..."
        python -m pip install -r requirements.txt
    }
}
else {
    Write-Error "requirements.txt 文件不存在"
    pause
    exit 1
}

# ============================================
# 第三步：配置环境变量
# ============================================
Write-Info ""
Write-ColorOutput Yellow "=========================================="
Write-ColorOutput Yellow "第三步：配置环境变量"
Write-ColorOutput Yellow "=========================================="

if (-not (Test-Path ".env")) {
    if (Test-Path ".env.example") {
        Copy-Item ".env.example" ".env"
        Write-Success "已创建 .env 文件"

        Write-Warning "请编辑 .env 文件，填入你的 API 密钥"
        Write-Info "使用命令: notepad .env"

        $response = Read-Host "是否现在打开编辑? (y/n)"
        if ($response -eq "y" -or $response -eq "Y") {
            notepad .env
            Write-Info "保存后按任意键继续..."
            pause
        }
    }
    else {
        Write-Error ".env.example 文件不存在"
        pause
        exit 1
    }
}
else {
    Write-Info ".env 文件已存在"
}

# ============================================
# 第四步：创建必要目录
# ============================================
Write-Info ""
Write-ColorOutput Yellow "=========================================="
Write-ColorOutput Yellow "第四步：创建必要目录"
Write-ColorOutput Yellow "=========================================="

$directories = @("data", "uploads", "logs", "data\chroma_db")
foreach ($dir in $directories) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
        Write-Success "已创建目录: $dir"
    }
    else {
        Write-Info "目录已存在: $dir"
    }
}

# ============================================
# 第五步：配置 Streamlit
# ============================================
Write-Info ""
Write-ColorOutput Yellow "=========================================="
Write-ColorOutput Yellow "第五步：配置 Streamlit"
Write-ColorOutput Yellow "=========================================="

if (-not (Test-Path ".streamlit")) {
    New-Item -ItemType Directory -Path ".streamlit" -Force | Out-Null
}

$configToml = @"
[server]
headless = true
port = 8501
enableCORS = false
enableXsrfProtection = true

[browser]
gatherUsageStats = false
serverAddress = "0.0.0.0"
"@

$configPath = ".streamlit\config.toml"
Set-Content -Path $configPath -Value $configToml -Encoding UTF8
Write-Success "Streamlit 配置完成"

# ============================================
# 第六步：配置防火墙
# ============================================
Write-Info ""
Write-ColorOutput Yellow "=========================================="
Write-ColorOutput Yellow "第六步：配置防火墙"
Write-ColorOutput Yellow "=========================================="

Write-Info "添加防火墙规则..."

$ports = @(8000, 8501)
foreach ($port in $ports) {
    $ruleName = "AI Stock Agent - Port $port"
    $existingRule = Get-NetFirewallRule -DisplayName $ruleName -ErrorAction SilentlyContinue

    if (-not $existingRule) {
        New-NetFirewallRule -DisplayName $ruleName -Direction Inbound -Protocol TCP -LocalPort $port -Action Allow | Out-Null
        Write-Success "已开放端口: $port"
    }
    else {
        Write-Info "端口 $port 已开放"
    }
}

# ============================================
# 第七步：测试启动
# ============================================
Write-Info ""
Write-ColorOutput Yellow "=========================================="
Write-ColorOutput Yellow "第七步：测试服务启动"
Write-ColorOutput Yellow "=========================================="

Write-Info "启动后端服务..."
$backendProcess = Start-Process -FilePath "python" -ArgumentList "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000" -PassThru -WindowStyle Hidden -RedirectStandardOutput "logs\backend.log" -RedirectStandardError "logs\backend-error.log"

Write-Info "等待后端启动..."
Start-Sleep -Seconds 10

# 检查后端是否启动成功
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -TimeoutSec 5 -UseBasicParsing
    if ($response.StatusCode -eq 200) {
        Write-Success "后端服务启动成功！"

        Write-Info "启动前端服务..."
        $frontendProcess = Start-Process -FilePath "streamlit" -ArgumentList "run", "frontend/streamlit_app.py", "--server.address=0.0.0.0", "--server.port=8501" -PassThru -WindowStyle Hidden -RedirectStandardOutput "logs\frontend.log" -RedirectStandardError "logs\frontend-error.log"

        Start-Sleep -Seconds 5
        Write-Success "前端服务启动成功！"
    }
}
catch {
    Write-Warning "服务可能需要手动启动，请查看日志"
}

# ============================================
# 完成
# ============================================
Write-Info ""
Write-ColorOutput Green "
==============================================
   部署完成！
==============================================

服务地址:
  • 前端: http://localhost:8501
  • 后端: http://localhost:8000
  • API文档: http://localhost:8000/docs

管理命令:
  • 查看日志: type logs\backend.log
  • 停止服务: .\stop-services.ps1
  • 重启服务: .\start-services.ps1

配置 Windows 服务（开机自启）:
  • 运行: .\install-python-service.ps1
"

# 获取服务器 IP
$ip = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object { $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.254.*" } | Select-Object -First 1 -ExpandProperty IPAddress)

if ($ip) {
    Write-Info "外网访问地址:"
    Write-ColorOutput White "  • 前端: http://$ip`:8501"
    Write-ColorOutput White "  • 后端: http://$ip`:8000"
}

Write-Success "部署完成！现在可以在浏览器中访问系统了"
pause
