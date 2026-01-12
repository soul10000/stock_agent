# ==============================================================================
# AI Stock Agent - 部署包打包脚本
# 用途: 将所有部署所需文件打包成压缩包，方便上传到服务器
# 使用方式: 以管理员身份运行 PowerShell，然后执行 .\package-deploy.ps1
# ==============================================================================

$ErrorActionPreference = "Stop"

# 颜色输出函数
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
   AI Stock Agent - 部署包打包工具
==============================================
"

# 获取项目根目录
$projectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$stockAgentDir = Join-Path $projectRoot "stock_agent"

Write-Info "项目目录: $projectRoot"
Write-Info "Stock Agent 目录: $stockAgentDir"

# 检查目录是否存在
if (-not (Test-Path $stockAgentDir)) {
    Write-Error "找不到 stock_agent 目录: $stockAgentDir"
    pause
    exit 1
}

# 创建临时打包目录
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$packageDir = Join-Path $env:TEMP "ai-stock-agent-deploy-$timestamp"
New-Item -ItemType Directory -Path $packageDir -Force | Out-Null
Write-Info "创建临时目录: $packageDir"

# 复制核心文件
Write-Info "复制核心文件..."

$coreFiles = @(
    "backend",
    "frontend",
    "requirements.txt",
    ".env.example",
    "Dockerfile",
    ".dockerignore"
)

foreach ($file in $coreFiles) {
    $sourcePath = Join-Path $stockAgentDir $file
    $destPath = Join-Path $packageDir $file

    if (Test-Path $sourcePath) {
        Copy-Item -Path $sourcePath -Destination $destPath -Recurse -Force
        Write-Success "已复制: $file"
    }
    else {
        Write-Warning "文件不存在，跳过: $file"
    }
}

# 创建必要目录
Write-Info "创建必要目录..."
$directories = @("data", "uploads", "logs", "nginx\ssl", "nginx\logs")
foreach ($dir in $directories) {
    $destPath = Join-Path $packageDir $dir
    New-Item -ItemType Directory -Path $destPath -Force | Out-Null

    # 创建 .gitkeep 文件
    $gitkeepPath = Join-Path $destPath ".gitkeep"
    "" | Out-File -FilePath $gitkeepPath -Encoding UTF8
}

# 复制 Windows 部署文件
Write-Info "复制 Windows 部署文件..."

$windowsFiles = @(
    "docker-compose.windows.yml",
    "deploy-windows.ps1",
    "install-service.ps1",
    "DEPLOY_WINDOWS.md",
    "iis\install-iis.ps1",
    "iis\web.config"
)

foreach ($file in $windowsFiles) {
    $sourcePath = Join-Path $stockAgentDir $file
    $destPath = Join-Path $packageDir $file

    if (Test-Path $sourcePath) {
        # 确保目标目录存在
        $destDir = Split-Path -Parent $destPath
        if (-not (Test-Path $destDir)) {
            New-Item -ItemType Directory -Path $destDir -Force | Out-Null
        }
        Copy-Item -Path $sourcePath -Destination $destPath -Force
        Write-Success "已复制: $file"
    }
    else {
        Write-Warning "文件不存在，跳过: $file"
    }
}

# 创建快速启动脚本
Write-Info "创建快速启动脚本..."
$quickStartScript = @"
# AI Stock Agent - 快速启动脚本
# 请先编辑 .env 文件填入 API 密钥

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  AI Stock Agent - 快速启动" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# 检查 .env 文件
if (-not (Test-Path .env)) {
    Write-Host "[警告] .env 文件不存在，正在从 .env.example 创建..." -ForegroundColor Yellow
    Copy-Item .env.example .env
    Write-Host "请先编辑 .env 文件，填入你的 DASHSCOPE_API_KEY" -ForegroundColor Yellow
    Write-Host "编辑命令: notepad .env" -ForegroundColor Yellow
    Write-Host ""
    $response = Read-Host "是否现在打开编辑? (y/n)"
    if ($response -eq "y" -or $response -eq "Y") {
        notepad .env
    }
    Write-Host "编辑完成后，请重新运行此脚本" -ForegroundColor Cyan
    pause
    exit
}

# 启动服务
Write-Host "启动 Docker 服务..." -ForegroundColor Cyan
docker-compose -f docker-compose.windows.yml up -d

Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host "  服务启动完成！" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""
Write-Host "访问地址:" -ForegroundColor White
Write-Host "  • 前端: http://localhost" -ForegroundColor Green
Write-Host "  • 后端: http://localhost:8000" -ForegroundColor Green
Write-Host "  • API文档: http://localhost:8000/docs" -ForegroundColor Green
Write-Host ""

# 获取本机 IP
$ip = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.254.*" } | Select-Object -First 1 -ExpandProperty IPAddress)
if ($ip) {
    Write-Host "公网访问地址（需要配置防火墙）:" -ForegroundColor White
    Write-Host "  • 前端: http://$ip" -ForegroundColor Yellow
    Write-Host "  • 后端: http://$ip:8000" -ForegroundColor Yellow
    Write-Host ""
}

Write-Host "常用命令:" -ForegroundColor White
Write-Host "  查看日志: docker-compose logs -f" -ForegroundColor Gray
Write-Host "  停止服务: docker-compose down" -ForegroundColor Gray
Write-Host "  重启服务: docker-compose restart" -ForegroundColor Gray
Write-Host ""
"@

$quickStartPath = Join-Path $packageDir "start.ps1"
Set-Content -Path $quickStartPath -Value $quickStartScript -Encoding UTF8
Write-Success "已创建: start.ps1"

# 创建 README 文件
Write-Info "创建 README 文件..."
$readmeContent = @"
# AI Stock Agent - 服务器部署包

## 📦 包含文件

\`\`\`
ai-stock-agent-deploy/
├── backend/                    # 后端服务
├── frontend/                   # 前端服务
├── requirements.txt            # Python 依赖
├── Dockerfile                  # Docker 镜像配置
├── .env.example                # 环境变量模板
├── docker-compose.windows.yml  # Docker Compose 配置
├── deploy-windows.ps1          # 一键部署脚本
├── install-service.ps1         # Windows 服务安装
├── start.ps1                   # 快速启动脚本
├── DEPLOY_WINDOWS.md           # 详细部署文档
├── iis/
│   ├── install-iis.ps1         # IIS 安装脚本
│   └── web.config              # IIS 配置
├── data/                       # 数据目录
├── uploads/                    # 上传目录
├── logs/                       # 日志目录
└── nginx/                      # Nginx 配置
\`\`\`

## 🚀 快速开始

### 1. 解压到服务器

将压缩包解压到服务器目录，例如：
\`\`\`
C:\inetpub\ai-stock-agent\
\`\`\`

### 2. 运行一键部署

右键 \`deploy-windows.ps1\`，选择"以管理员身份运行 PowerShell"

### 3. 配置 API 密钥

\`\`\`powershell
notepad .env
\`\`\`

填入：
\`\`\`
DASHSCOPE_API_KEY=你的通义千问API密钥
\`\`\`

### 4. 启动服务

\`\`\`powershell
.\start.ps1
\`\`\`

### 5. 访问系统

打开浏览器访问：
- 前端：\`http://服务器IP\`
- 后端：\`http://服务器IP:8000/docs\`

## 📖 详细文档

请查看 \`DEPLOY_WINDOWS.md\` 获取完整部署指南。

## 🔧 可选配置

### 安装 IIS 反向代理
\`\`\`powershell
.\iis\install-iis.ps1
\`\`\`

### 配置 Windows 服务（开机自启）
\`\`\`powershell
.\install-service.ps1
\`\`\`

## 📞 支持

- 部署文档：DEPLOY_WINDOWS.md
- API 文档：http://服务器IP:8000/docs

---

**版本**: 1.0.0
**更新日期**: $(Get-Date -Format "yyyy-MM-dd")
"@

$readmePath = Join-Path $packageDir "README.md"
Set-Content -Path $readmePath -Value $readmeContent -Encoding UTF8
Write-Success "已创建: README.md"

# 创建 .gitkeep 文件
$gitkeepDirs = @("data", "uploads", "logs", "nginx\ssl", "nginx\logs")
foreach ($dir in $gitkeepDirs) {
    $gitkeepPath = Join-Path $packageDir $dir ".gitkeep"
    if (-not (Test-Path $gitkeepPath)) {
        "" | Out-File -FilePath $gitkeepPath -Encoding UTF8
    }
}

# 打包成压缩文件
Write-Info "正在打包..."

$outputDir = $PSScriptRoot
$zipFileName = "ai-stock-agent-deploy-windows-$timestamp.zip"
$zipFilePath = Join-Path $outputDir $zipFileName

# 删除旧的压缩包（保留最近 5 个）
$oldZips = Get-ChildItem -Path $outputDir -Filter "ai-stock-agent-deploy-windows-*.zip" | Sort-Object LastWriteTime -Descending | Select-Object -Skip 5
foreach ($oldZip in $oldZips) {
    Write-Info "删除旧压缩包: $($oldZip.Name)"
    Remove-Item -Path $oldZip.FullName -Force
}

# 创建压缩包
try {
    Compress-Archive -Path "$packageDir\*" -DestinationPath $zipFilePath -Force
    Write-Success "压缩包创建成功"
}
catch {
    Write-Error "压缩失败: $_"
    pause
    exit 1
}

# 获取文件大小
$fileSize = (Get-Item $zipFilePath).Length
$fileSizeMB = [math]::Round($fileSize / 1MB, 2)

# 清理临时目录
Write-Info "清理临时目录..."
Remove-Item -Path $packageDir -Recurse -Force

# 显示结果
Write-ColorOutput Green "
==============================================
   打包完成！
==============================================

压缩包信息:
  • 文件名: $zipFileName
  • 位置:   $zipFilePath
  • 大小:   $fileSizeMB MB

下一步:
  1. 将压缩包上传到服务器（使用 FTP、SCP 或远程桌面）
  2. 在服务器上解压到目标目录
  3. 运行 deploy-windows.ps1 开始部署

上传方式:
  • 远程桌面: 直接复制粘贴文件
  • FTP/SFTP: 使用 FileZilla 等工具
  • PowerShell: \`scp $zipFilePath user@server:/path/\`

感谢使用 AI Stock Agent！
"
Write-Success "打包完成！"

# 询问是否打开文件所在目录
$response = Read-Host "是否打开文件所在目录? (y/n)"
if ($response -eq "y" -or $response -eq "Y") {
    Invoke-Item $outputDir
}

pause
