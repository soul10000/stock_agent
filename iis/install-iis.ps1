# ==============================================================================
# AI Stock Agent - IIS 反向代理安装脚本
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
   AI Stock Agent - IIS 反向代理安装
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

# 安装 IIS
Write-Info "安装 IIS 及相关功能..."
Install-WindowsFeature -Name Web-Server -IncludeManagementTools -Confirm:$false
Install-WindowsFeature -Name Web-Mgmt-Tools -Confirm:$false
Install-WindowsFeature -Name Web-Default-Doc -Confirm:$false
Install-WindowsFeature -Name Web-Static-Content -Confirm:$false
Install-WindowsFeature -Name Web-Http-Redirect -Confirm:$false
Install-WindowsFeature -Name Web-Http-Logging -Confirm:$false
Install-WindowsFeature -Name Web-Stat-Compression -Confirm:$false
Install-WindowsFeature -Name Web-Dyn-Compression -Confirm:$false
Install-WindowsFeature -Name Web-Filtering -Confirm:$false
Install-WindowsFeature -Name Web-WebSocket -Confirm:$false
Write-Success "IIS 安装完成"

# 安装 URL Rewrite 模块
Write-Info "安装 URL Rewrite 模块..."
$urlRewriteUrl = "https://download.microsoft.com/download/C/9/E/C9E8180D-4E51-40A6-A9BF-6CA45E62009D/rewrite_amd64_en-US.msi"
$urlRewriteInstaller = Join-Path $env:TEMP "rewrite_amd64_en-US.msi"

try {
    if (-not (Test-Path "C:\Windows\system32\inetsrv\rewrite.dll")) {
        Invoke-WebRequest -Uri $urlRewriteUrl -OutFile $urlRewriteInstaller -UseBasicParsing
        Start-Process msiexec.exe -ArgumentList "/i `"$urlRewriteInstaller`" /quiet /norestart" -Wait
        Remove-Item $urlRewriteInstaller -Force -ErrorAction SilentlyContinue
        Write-Success "URL Rewrite 模块安装完成"
    }
    else {
        Write-Info "URL Rewrite 模块已安装"
    }
}
catch {
    Write-Warning "URL Rewrite 安装失败，请手动安装: $urlRewriteUrl"
}

# 安装 Application Request Routing (ARR)
Write-Info "安装 Application Request Routing (ARR)..."
$arrUrl = "https://download.microsoft.com/download/5/0/A/50A09E18-82D4-4B84-8E61-2314E279272D/webfarm_v1.1_amd64_en-US.msi"
$arrInstaller = Join-Path $env:TEMP "webfarm_v1.1_amd64_en-US.msi"

try {
    if (-not (Test-Path "C:\Windows\System32\inetsrv\arr.dll")) {
        Invoke-WebRequest -Uri $arrUrl -OutFile $arrInstaller -UseBasicParsing
        Start-Process msiexec.exe -ArgumentList "/i `"$arrInstaller`" /quiet /norestart" -Wait
        Remove-Item $arrInstaller -Force -ErrorAction SilentlyContinue
        Write-Success "Application Request Routing 安装完成"
    }
    else {
        Write-Info "Application Request Routing 已安装"
    }
}
catch {
    Write-Warning "ARR 安装失败，请手动安装: $arrUrl"
}

# 配置 ARR 代理
Write-Info "配置 ARR 代理..."
try {
    Import-Module WebAdministration
    Set-WebConfigurationProperty -PSPath "MACHINE/WEBROOT/APPHOST" -Filter "system.webServer/proxy" -Name "enabled" -Value "true"
    Set-WebConfigurationProperty -PSPath "MACHINE/WEBROOT/APPHOST" -Filter "system.webServer/proxy" -Name "httpVersion" -Value "Http11"
    Write-Success "ARR 代理已启用"
}
catch {
    Write-Warning "ARR 配置失败: $_"
}

# 创建网站
Write-Info "配置 IIS 网站..."
$siteName = "AI Stock Agent"
$physicalPath = (Get-Location).Path
$port = 80

try {
    # 检查网站是否已存在
    if (Get-Website -Name $siteName -ErrorAction SilentlyContinue) {
        Write-Info "网站 '$siteName' 已存在，跳过创建"
    }
    else {
        # 创建新网站
        New-Website -Name $siteName -PhysicalPath $physicalPath -Port $port -Force
        Write-Success "网站 '$siteName' 已创建，端口: $port"
    }
}
catch {
    Write-Error "创建网站失败: $_"
}

# 复制 web.config
Write-Info "配置 web.config..."
if (Test-Path "iis\web.config") {
    Copy-Item "iis\web.config" "web.config" -Force
    Write-Success "web.config 已复制到网站根目录"
}
else {
    Write-Warning "iis\web.config 文件不存在"
}

# 启用 WebSocket
Write-Info "启用 WebSocket 支持..."
try {
    Import-Module WebAdministration
    Set-WebConfigurationProperty -PSPath "MACHINE/WEBROOT/APPHOST" -Filter "system.webServer/webSocket" -Name "enabled" -Value "true"
    Write-Success "WebSocket 已启用"
}
catch {
    Write-Warning "WebSocket 配置失败: $_"
}

# 配置防火墙
Write-Info "配置防火墙..."
try {
    New-NetFirewallRule -DisplayName "AI Stock Agent - HTTP" -Direction Inbound -Protocol TCP -LocalPort 80 -Action Allow -ErrorAction SilentlyContinue
    New-NetFirewallRule -DisplayName "AI Stock Agent - HTTPS" -Direction Inbound -Protocol TCP -LocalPort 443 -Action Allow -ErrorAction SilentlyContinue
    Write-Success "防火墙规则已添加"
}
catch {
    Write-Warning "防火墙配置失败: $_"
}

Write-ColorOutput Green "
==============================================
   IIS 安装完成！
==============================================

下一步操作:
  1. 确保 Docker 容器正在运行
     docker-compose up -d

  2. 检查网站状态
     Get-Website -Name 'AI Stock Agent'

  3. 打开浏览器访问
     http://localhost
     http://你的服务器IP

注意事项:
  • 如果使用域名，请在 DNS 中添加 A 记录
  • 如需 HTTPS，请在 IIS 中绑定 SSL 证书
  • 确保端口 80 未被其他程序占用

配置 SSL:
  1. 在 IIS 管理器中选择网站
  2. 点击'绑定'
  3. 添加 HTTPS 绑定并选择证书
"

Write-Success "IIS 反向代理安装完成！"
pause
