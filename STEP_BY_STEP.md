# AI Stock Agent - Windows Server 部署详细步骤

每一步都有具体操作，请按顺序执行。

---

## 第一步：准备服务器文件

### 1.1 在服务器上创建项目目录

```powershell
# 以管理员身份打开 PowerShell，执行：
mkdir C:\ai-stock-agent
cd C:\ai-stock-agent
```

### 1.2 上传项目文件到服务器

**方式一：远程桌面（最简单）**
1. 在本地电脑压缩整个 `stock_agent` 文件夹
2. 远程桌面连接服务器
3. 将压缩包复制到 `C:\ai-stock-agent\`
4. 右键压缩包 → 解压到当前文件夹

**方式二：使用 WinSCP**
1. 下载 WinSCP: https://winscp.net/
2. 连接到服务器（输入 IP、用户名、密码）
3. 拖拽 `stock_agent` 文件夹到服务器

### 1.3 验证文件完整性

```powershell
# 在服务器上执行
cd C:\ai-stock-agent\stock_agent
dir

# 应该看到以下文件/文件夹：
# - backend/
# - frontend/
# - requirements.txt
# - Dockerfile
# - docker-compose.windows.yml
# - deploy-windows.ps1
# - .env.example
```

---

## 第二步：安装 Docker Desktop

### 2.1 下载 Docker Desktop

在服务器浏览器中打开：
```
https://www.docker.com/products/docker-desktop/
```

点击 "Download for Windows"

### 2.2 安装 Docker Desktop

```powershell
# 找到下载的安装程序（通常在 Downloads 文件夹）
# 双击运行 Docker Desktop Installer.exe
# 按提示完成安装
```

安装选项：
- ✅ 勾选 "Use WSL 2 instead of Hyper-V"（如果可用）
- ✅ 勾选 "Add shortcut to desktop"

### 2.3 启动 Docker Desktop

```powershell
# 安装完成后，双击桌面上的 Docker Desktop 图标
# 等待 Docker 启动（托盘图标变为绿色/正常状态）
```

### 2.4 验证 Docker 安装

```powershell
# 打开新的 PowerShell 窗口，执行：
docker --version
docker-compose --version

# 应该看到类似输出：
# Docker version 24.0.7
# Docker Compose version v2.23.0
```

**如果命令不识别，重启电脑或重新登录。**

---

## 第三步：配置环境变量

### 3.1 创建 .env 文件

```powershell
cd C:\ai-stock-agent\stock_agent

# 复制模板文件
copy .env.example .env

# 编辑文件
notepad .env
```

### 3.2 填入 API 密钥

在打开的记事本中，找到并修改：

```env
# 填入你的通义千问 API 密钥（必需）
DASHSCOPE_API_KEY=sk-你的密钥

# 其他配置保持默认即可
DATABASE_URL=sqlite:///data/stock_agent.db
VECTOR_DB_PATH=/app/data/chroma_db
```

**获取 API 密钥：**
1. 访问：https://dashscope.aliyun.com/
2. 登录阿里云账号
3. 进入 "API-KEY 管理"
4. 创建新的 API Key
5. 复制密钥粘贴到 `.env` 文件

保存并关闭记事本。

---

## 第四步：创建必要的目录

```powershell
cd C:\ai-stock-agent\stock_agent

# 创建目录
mkdir data
mkdir uploads
mkdir logs
mkdir nginx\ssl
mkdir nginx\logs

# 验证
dir data
dir uploads
dir logs
```

---

## 第五步：构建并启动服务

### 5.1 构建镜像（首次运行需要时间）

```powershell
cd C:\ai-stock-agent\stock_agent

# 构建镜像（这可能需要 10-20 分钟）
docker-compose -f docker-compose.windows.yml build

# 看到 "Successfully built" 表示成功
```

**如果构建失败，检查：**
- ✅ Docker Desktop 是否正在运行
- ✅ 网络连接是否正常
- ✅ 是否有足够的磁盘空间（至少 10GB）

### 5.2 启动服务

```powershell
# 启动所有服务
docker-compose -f docker-compose.windows.yml up -d

# 应该看到输出：
# Creating ai-stock-backend ... done
# Creating ai-stock-frontend ... done
# Creating ai-stock-nginx ... done
```

### 5.3 检查服务状态

```powershell
# 查看容器状态
docker-compose -f docker-compose.windows.yml ps

# 应该看到三个服务都是 "Up" 状态：
# NAME                   STATUS          PORTS
# ai-stock-backend       Up 2 minutes    0.0.0.0:8000->8000/tcp
# ai-stock-frontend      Up 2 minutes    0.0.0.0:8501->8501/tcp
# ai-stock-nginx         Up 2 minutes    0.0.0.0:80->80/tcp
```

---

## 第六步：配置防火墙

```powershell
# 以管理员身份运行 PowerShell

# 开放端口 80
New-NetFirewallRule -DisplayName "AI Stock Agent - HTTP" -Direction Inbound -Protocol TCP -LocalPort 80 -Action Allow

# 开放端口 443（可选，用于 HTTPS）
New-NetFirewallRule -DisplayName "AI Stock Agent - HTTPS" -Direction Inbound -Protocol TCP -LocalPort 443 -Action Allow

# 开放端口 8000（后端 API）
New-NetFirewallRule -DisplayName "AI Stock Agent - Backend" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow

# 开放端口 8501（前端）
New-NetFirewallRule -DisplayName "AI Stock Agent - Frontend" -Direction Inbound -Protocol TCP -LocalPort 8501 -Action Allow

# 验证规则
Get-NetFirewallRule | Where-Object {$_.DisplayName -like "*AI Stock*"}
```

---

## 第七步：测试访问

### 7.1 本地测试（在服务器上）

打开服务器上的浏览器（Edge 或 Chrome）：

```
http://localhost
```

**如果看到 AI Stock Agent 界面，说明前端成功！**

测试后端 API：
```
http://localhost:8000/docs
```

**如果看到 Swagger API 文档，说明后端成功！**

### 7.2 获取服务器 IP

```powershell
# 查看 IP 地址
ipconfig

# 找到 "IPv4 地址"，例如：192.168.1.100
```

### 7.3 外网访问测试

在另一台电脑的浏览器中访问：
```
http://服务器IP地址
```

**例如：** `http://192.168.1.100`

---

## 第八步：配置域名（可选）

### 8.1 添加 DNS 解析

在你的域名服务商（阿里云/腾讯云）添加 A 记录：

| 主机记录 | 记录类型 | 记录值 |
|---------|---------|--------|
| @ | A | 服务器公网 IP |
| www | A | 服务器公网 IP |

### 8.2 等待 DNS 生效

通常需要 10 分钟到 24 小时

### 8.3 测试域名访问

```
http://your-domain.com
http://www.your-domain.com
```

---

## 常见问题排查

### 问题 1：Docker 命令不识别

**原因：** Docker 未正确安装或未重启

**解决：**
```powershell
# 重启电脑
Restart-Computer

# 重新登录后检查
docker --version
```

### 问题 2：容器启动失败

**排查步骤：**
```powershell
# 查看日志
docker-compose -f docker-compose.windows.yml logs backend

# 查看详细错误
docker-compose -f docker-compose.windows.yml logs --tail=50
```

**常见原因：**
- `.env` 文件配置错误
- 端口被占用
- 磁盘空间不足

### 问题 3：无法从外网访问

**检查清单：**
```powershell
# 1. 检查防火墙
Get-NetFirewallRule | Where-Object {$_.DisplayName -like "*AI Stock*"}

# 2. 检查容器是否运行
docker ps

# 3. 检查端口监听
netstat -ano | findstr :80
```

### 问题 4：页面显示错误

**解决：**
```powershell
# 重启服务
docker-compose -f docker-compose.windows.yml restart

# 清除缓存重建
docker-compose -f docker-compose.windows.yml down
docker-compose -f docker-compose.windows.yml up -d --force-recreate
```

---

## 快速命令参考

```powershell
# 进入项目目录
cd C:\ai-stock-agent\stock_agent

# 启动服务
docker-compose -f docker-compose.windows.yml up -d

# 停止服务
docker-compose -f docker-compose.windows.yml down

# 重启服务
docker-compose -f docker-compose.windows.yml restart

# 查看日志
docker-compose -f docker-compose.windows.yml logs -f

# 查看状态
docker-compose -f docker-compose.windows.yml ps
```

---

## 成功标志

部署成功的标志：

✅ `docker ps` 显示三个容器都是 "Up" 状态
✅ 访问 `http://localhost` 显示前端界面
✅ 访问 `http://localhost:8000/docs` 显示 API 文档
✅ 外网可以通过 IP 访问

---

## 需要帮助？

如果遇到问题，请提供以下信息：

1. 错误信息截图
2. `docker ps` 的输出
3. `docker-compose logs` 的输出
4. 防火墙规则截图
