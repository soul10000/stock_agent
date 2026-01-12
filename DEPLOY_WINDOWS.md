# AI Stock Agent - Windows Server 部署指南

本文档专门为 **Windows Server 2019/2022** 环境提供完整的部署方案。

## 📋 目录

1. [系统要求](#系统要求)
2. [快速部署](#快速部署)
3. [Docker 方式部署](#docker-方式部署)
4. [IIS 反向代理](#iis-反向代理)
5. [Windows 服务配置](#windows-服务配置)
6. [域名和 HTTPS](#域名和-https)
7. [常用操作](#常用操作)
8. [故障排查](#故障排查)

---

## 💻 系统要求

| 项目 | 要求 |
|------|------|
| **操作系统** | Windows Server 2019/2022 |
| **内存** | 最低 4GB，推荐 8GB+ |
| **磁盘** | 最低 20GB 可用空间 |
| **网络** | 公网 IP 或域名 |

### Windows Server 2019 特别说明

- ✅ **无需安装 Python** - Docker 容器自带完整环境
- ✅ **无需安装 Node.js** - 前后端都在 Docker 中运行
- ✅ 支持一键部署脚本自动配置

---

## 🚀 快速部署

### 第一步：准备项目文件

将整个 `stock_agent` 文件夹复制到服务器，例如：

```
C:\inetpub\ai-stock-agent\
```

### 第二步：运行一键部署脚本

1. 右键点击 `deploy-windows.ps1`
2. 选择 **"使用 PowerShell 运行"**
3. 如果提示权限问题，选择 **"以管理员身份运行"**

或者手动执行：

```powershell
# 以管理员身份打开 PowerShell
cd C:\inetpub\ai-stock-agent
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
.\deploy-windows.ps1
```

### 第三步：配置 API 密钥

```powershell
# 编辑 .env 文件
notepad .env

# 填入必要的配置：
# DASHSCOPE_API_KEY=你的通义千问API密钥
```

### 第四步：重启服务

```powershell
docker-compose restart
```

### 第五步：访问系统

打开浏览器访问：
- 前端界面：`http://服务器IP`
- 后端 API：`http://服务器IP:8000/docs`

---

## 🐳 Docker 方式部署

### 方式一：自动安装 Docker（推荐）

使用 `deploy-windows.ps1` 脚本会自动下载并安装 Docker Desktop。

### 方式二：手动安装 Docker

**1. 下载 Docker Desktop**

访问：https://www.docker.com/products/docker-desktop/

**2. 安装 Docker Desktop**

双击下载的安装包，按提示完成安装。

**3. 启动 Docker Desktop**

安装完成后启动 Docker Desktop，确保其状态为 "Running"。

**4. 验证安装**

```powershell
docker --version
docker-compose --version
```

### 启动服务

```powershell
# 进入项目目录
cd C:\inetpub\ai-stock-agent

# 启动服务
docker-compose up -d

# 查看服务状态
docker-compose ps
```

---

## 🌐 IIS 反向代理

IIS 可以作为反向代理，将 80 端口的请求转发到 Docker 容器。

### 安装 IIS 和反向代理模块

```powershell
# 以管理员身份运行
cd C:\inetpub\ai-stock-agent
.\iis\install-iis.ps1
```

脚本会自动安装：
- IIS Web 服务器
- URL Rewrite 模块
- Application Request Routing (ARR)
- WebSocket 支持

### 手动安装 IIS（备选方案）

如果自动安装失败，可以手动安装：

**1. 启用 IIS 功能**

```powershell
Install-WindowsFeature -Name Web-Server -IncludeManagementTools
```

**2. 安装 URL Rewrite**

下载：https://www.iis.net/downloads/microsoft/url-rewrite

**3. 安装 ARR**

下载：https://www.iis.net/downloads/microsoft/application-request-routing

**4. 启用代理功能**

打开 IIS 管理器：
1. 点击服务器节点
2. 双击 "Application Request Routing Cache"
3. 点击右侧 "Server Proxy Settings"
4. 勾选 "Enable proxy"
5. 点击 "Apply"

### 配置网站

**1. 创建网站**

1. 打开 IIS 管理器
2. 右键 "网站" → "添加网站"
3. 填写信息：
   - 网站名称：`AI Stock Agent`
   - 物理路径：`C:\inetpub\ai-stock-agent`
   - 端口：`80`
4. 点击 "确定"

**2. 配置 web.config**

`web.config` 文件已包含反向代理规则，确保它在网站根目录。

**3. 测试访问**

访问：`http://服务器IP`

---

## 🔄 Windows 服务配置

将 Docker Compose 注册为 Windows 服务，实现开机自启。

### 安装服务

```powershell
# 以管理员身份运行
cd C:\inetpub\ai-stock-agent
.\install-service.ps1
```

脚本会自动：
1. 下载 NSSM (Non-Sucking Service Manager)
2. 创建启动和停止脚本
3. 注册 Windows 服务
4. 配置服务为自动启动
5. 启动服务

### 管理服务

```powershell
# 查看服务状态
Get-Service AIStockAgent

# 启动服务
Start-Service AIStockAgent

# 停止服务
Stop-Service AIStockAgent

# 重启服务
Restart-Service AIStockAgent

# 删除服务
nssm remove AIStockAgent confirm
```

### 服务自动恢复

服务已配置自动恢复策略：
- 服务意外退出时自动重启
- 启动延迟：10 秒
- 重启次数：无限制

---

## 🌐 域名和 HTTPS

### 配置域名

**1. DNS 配置**

在你的域名服务商（如阿里云、腾讯云、GoDaddy）添加 A 记录：

| 类型 | 主机记录 | 记录值 |
|------|----------|--------|
| A    | @        | 服务器 IP |
| A    | www      | 服务器 IP |

**2. 修改 IIS 绑定**

1. 打开 IIS 管理器
2. 选择 "AI Stock Agent" 网站
3. 点击右侧 "绑定"
4. 添加绑定：
   - 类型：`http`
   - 主机名：`your-domain.com`
5. 点击 "确定"

### 配置 HTTPS (SSL)

**方式一：使用 Let's Encrypt 免费证书**

1. 下载 win-acme：
   https://www.win-acme.com/

2. 运行 wacs.exe：
   ```
   wacs.exe
   ```

3. 按提示操作：
   - 选择创建新证书
   - 输入域名
   - 选择 IIS 绑定
   - 自动完成证书申请和绑定

**方式二：使用商业证书**

1. 购买 SSL 证书
2. 在 IIS 中导入证书：
   - 打开 IIS 管理器
   - 点击服务器根节点
   - 双击 "服务器证书"
   - 点击 "导入"
   - 选择证书文件

3. 绑定 HTTPS：
   - 选择网站
   - 点击 "绑定"
   - 添加 HTTPS 绑定
   - 选择 SSL 证书

### 强制 HTTPS

修改 `web.config`，添加重写规则：

```xml
<rule name="HTTP to HTTPS redirect" stopProcessing="true">
  <match url="(.*)" />
  <conditions>
    <add input="{HTTPS}" pattern="off" ignoreCase="true" />
  </conditions>
  <action type="Redirect" url="https://{HTTP_HOST}/{R:1}" redirectType="Permanent" />
</rule>
```

---

## 📝 常用操作

### Docker 服务管理

```powershell
# 启动所有服务
docker-compose up -d

# 停止所有服务
docker-compose down

# 重启服务
docker-compose restart

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs backend
docker-compose logs frontend
```

### 更新部署

```powershell
# 1. 拉取最新代码
git pull

# 2. 重新构建镜像
docker-compose build --no-cache

# 3. 重启服务
docker-compose down
docker-compose up -d
```

### 数据备份

```powershell
# 创建备份目录
New-Item -ItemType Directory -Path "backup" -Force

# 备份数据库
Copy-Item "data\stock_agent.db" "backup\stock_agent_$(Get-Date -Format 'yyyyMMdd').db"

# 备份整个数据目录
Compress-Archive -Path "data","uploads" -DestinationPath "backup\backup_$(Get-Date -Format 'yyyyMMdd').zip"
```

### 清理磁盘空间

```powershell
# 清理未使用的镜像
docker image prune -a

# 清理未使用的容器
docker container prune

# 清理未使用的卷
docker volume prune

# 清理所有未使用资源
docker system prune -a
```

### 查看日志

```powershell
# Docker 日志
docker-compose logs -f --tail=100

# Windows 服务日志
Get-Content "logs\service-out.log" -Tail 100
Get-Content "logs\service-err.log" -Tail 100

# IIS 日志
Get-Content "C:\inetpub\logs\LogFiles\*.log" -Tail 100
```

---

## 🔍 故障排查

### Docker 服务无法启动

**问题：** Docker Desktop 无法启动

**解决方案：**
1. 确保 Hyper-V 已启用
2. 检查虚拟化是否启用：
   ```powershell
   Get-ComputerInfo -Property HyperVisorPresent
   ```
3. 重启 Docker Desktop

### 容器启动失败

**问题：** docker-compose up 失败

**排查步骤：**
```powershell
# 查看详细错误
docker-compose logs backend

# 检查端口占用
netstat -ano | findstr :8000
netstat -ano | findstr :8501

# 重新构建镜像
docker-compose build --no-cache
```

### IIS 返回 502 错误

**问题：** 访问网站返回 502 Bad Gateway

**解决方案：**
1. 确认 Docker 容器正在运行
2. 检查 ARR 代理是否启用
3. 确认端口配置正确（8000, 8501）

### 无法访问公网

**排查清单：**
1. ✅ 防火墙是否开放端口 80、443
2. ✅ 路由器/云服务器安全组是否放行端口
3. ✅ Docker 容器是否正在运行
4. ✅ IIS 网站是否已启动

```powershell
# 检查防火墙规则
Get-NetFirewallRule | Where-Object {$_.DisplayName -like "*AI Stock*"}

# 检查端口监听
netstat -ano | findstr :80
```

### Windows 服务无法启动

**问题：** 服务启动后立即停止

**解决方案：**
```powershell
# 查看服务日志
Get-Content "logs\service-out.log" -Tail 50
Get-Content "logs\service-err.log" -Tail 50

# 检查 Docker Desktop 是否运行
Get-Process "*Docker*"

# 手动测试启动脚本
powershell -ExecutionPolicy Bypass -File .\start-service.ps1
```

---

## 📞 支持

**访问地址：**
- 前端：`http://服务器IP` 或 `http://你的域名`
- API 文档：`http://服务器IP:8000/docs`

**日志位置：**
- Docker：`docker-compose logs`
- Windows 服务：`logs\service-*.log`
- IIS：`C:\inetpub\logs\LogFiles\`

**获取帮助：**
- 项目 Issues
- Docker 文档：https://docs.docker.com/
- IIS 文档：https://docs.microsoft.com/iis

---

## 🔐 安全建议

1. **启用 HTTPS**：使用 SSL 证书保护数据传输
2. **配置防火墙**：只开放必要的端口（80、443）
3. **定期更新**：保持 Windows Server 和 Docker 最新
4. **备份数据**：定期备份数据库和上传文件
5. **监控日志**：定期检查访问和错误日志

---

**祝你部署顺利！🎉**
