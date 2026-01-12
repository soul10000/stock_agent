# AI Stock Agent - 服务器部署指南

本文档提供完整的服务器部署方案，实现公网访问。

## 📋 目录

1. [快速部署](#快速部署)
2. [手动部署](#手动部署)
3. [域名配置](#域名配置)
4. [SSL 证书配置](#ssl-证书配置)
5. [开机自启](#开机自启)
6. [常用操作](#常用操作)
7. [故障排查](#故障排查)

---

## 🚀 快速部署

### 1. 准备工作

**服务器要求:**
- 操作系统: Ubuntu 20.04+, Debian 11+, CentOS 8+, Alibaba Cloud Linux
- 内存: 最低 2GB，推荐 4GB+
- 磁盘: 最低 10GB
- 网络: 公网 IP

**本地准备:**
```bash
# 1. 在项目根目录执行
cd stock_agent

# 2. 打包项目（可选，或直接上传整个文件夹）
tar -czf ai-stock-agent.tar.gz \
    backend/ \
    frontend/ \
    data/ \
    uploads/ \
    requirements.txt \
    .env.example \
    Dockerfile \
    docker-compose.yml \
    nginx/ \
    deploy.sh \
    ai-stock-agent.service \
    DEPLOY.md
```

### 2. 上传到服务器

**方式一: SCP 上传**
```bash
# 替换为你的服务器 IP 和用户名
scp ai-stock-agent.tar.gz user@your-server-ip:/tmp/
```

**方式二: 使用 Git（推荐）**
```bash
# 在服务器上
git clone <你的仓库地址>
cd <项目目录>/stock_agent
```

### 3. 一键部署

```bash
# 1. SSH 登录服务器
ssh user@your-server-ip

# 2. 解压（如果使用压缩包）
cd /tmp
tar -xzf ai-stock-agent.tar.gz
cd stock_agent

# 3. 赋予执行权限
chmod +x deploy.sh

# 4. 运行一键部署脚本
sudo ./deploy.sh
```

### 4. 配置 API 密钥

```bash
# 编辑 .env 文件
nano .env

# 填入必要的配置：
# DASHSCOPE_API_KEY=your_dashscope_api_key_here
```

### 5. 重启服务

```bash
docker-compose restart
```

---

## 🔧 手动部署

如果不使用一键脚本，可以按以下步骤手动部署：

### 1. 安装 Docker

**Ubuntu/Debian:**
```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
```

**CentOS/RHEL:**
```bash
sudo yum install -y docker-ce docker-ce-cli containerd.io
sudo systemctl start docker
sudo systemctl enable docker
```

### 2. 安装 Docker Compose

```bash
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

### 3. 配置防火墙

```bash
# Ubuntu/Debian (UFW)
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 8000/tcp
sudo ufw allow 8501/tcp

# CentOS/RHEL (firewalld)
sudo firewall-cmd --permanent --add-port=80/tcp
sudo firewall-cmd --permanent --add-port=443/tcp
sudo firewall-cmd --permanent --add-port=8000/tcp
sudo firewall-cmd --permanent --add-port=8501/tcp
sudo firewall-cmd --reload
```

### 4. 启动服务

```bash
# 构建镜像
docker-compose build

# 启动服务
docker-compose up -d

# 查看状态
docker-compose ps
```

---

## 🌐 域名配置

### 1. 配置 DNS 解析

在你的域名服务商（如阿里云、腾讯云）添加 A 记录：

| 类型 | 主机记录 | 记录值 |
|------|----------|--------|
| A    | @        | 服务器 IP |
| A    | www      | 服务器 IP |

### 2. 修改 Nginx 配置

```bash
# 编辑 Nginx 配置
nano nginx/conf.d/ai-stock.conf

# 修改 server_name 为你的域名
server_name your-domain.com www.your-domain.com;

# 保存后重启 nginx
docker-compose restart nginx
```

---

## 🔒 SSL 证书配置 (HTTPS)

### 方式一: Let's Encrypt 免费证书

**1. 安装 Certbot:**
```bash
sudo apt-get install certbot  # Ubuntu/Debian
sudo yum install certbot      # CentOS/RHEL
```

**2. 获取证书:**
```bash
# 停止 nginx（避免端口冲突）
docker-compose stop nginx

# 获取证书
sudo certbot certonly --standalone -d your-domain.com -d www.your-domain.com

# 证书将保存在: /etc/letsencrypt/live/your-domain.com/
```

**3. 复制证书到项目目录:**
```bash
mkdir -p nginx/ssl
cp /etc/letsencrypt/live/your-domain.com/fullchain.pem nginx/ssl/
cp /etc/letsencrypt/live/your-domain.com/privkey.pem nginx/ssl/
```

**4. 修改 Nginx 配置启用 HTTPS:**
```bash
nano nginx/conf.d/ai-stock.conf

# 取消 HTTPS 部分的注释
# 修改 SSL 证书路径
```

**5. 重启服务:**
```bash
docker-compose restart nginx
```

### 方式二: 使用云服务商证书

如果使用阿里云/腾讯云等，下载证书后放入 `nginx/ssl/` 目录。

### 证书自动续期

```bash
# 添加 crontab
sudo crontab -e

# 添加以下行（每月1号凌晨3点自动续期）
0 3 1 * * certbot renew --quiet && cp /etc/letsencrypt/live/your-domain.com/*.pem /path/to/nginx/ssl/ && docker-compose restart nginx
```

---

## 🔄 开机自启

### 方式一: Systemd 服务

```bash
# 1. 复制服务文件
sudo cp ai-stock-agent.service /etc/systemd/system/

# 2. 修改工作目录路径
sudo sed -i 's|/opt/ai-stock-agent|'$(pwd)'|g' /etc/systemd/system/ai-stock-agent.service

# 3. 重载并启用服务
sudo systemctl daemon-reload
sudo systemctl enable ai-stock-agent
sudo systemctl start ai-stock-agent

# 查看状态
sudo systemctl status ai-stock-agent
```

### 方式二: Docker 自动重启

服务已在 `docker-compose.yml` 中配置 `restart: unless-stopped`，Docker 服务启动时会自动启动容器。

---

## 📝 常用操作

### 服务管理

```bash
# 启动服务
docker-compose up -d

# 停止服务
docker-compose down

# 重启服务
docker-compose restart

# 重启单个服务
docker-compose restart backend
docker-compose restart frontend
docker-compose restart nginx

# 查看服务状态
docker-compose ps

# 查看资源占用
docker stats
```

### 日志查看

```bash
# 查看所有日志
docker-compose logs

# 查看特定服务日志
docker-compose logs backend
docker-compose logs frontend
docker-compose logs nginx

# 实时跟踪日志
docker-compose logs -f

# 查看最近 100 行
docker-compose logs --tail=100
```

### 更新部署

```bash
# 1. 拉取最新代码
git pull

# 2. 重新构建镜像
docker-compose build --no-cache

# 3. 重启服务
docker-compose down
docker-compose up -d
```

### 数据备份

```bash
# 备份数据库
cp data/stock_agent.db data/backup/stock_agent_$(date +%Y%m%d).db

# 备份整个数据目录
tar -czf backup_$(date +%Y%m%d).tar.gz data/ uploads/

# 恢复数据
tar -xzf backup_20240101.tar.gz
```

### 清理磁盘

```bash
# 清理未使用的镜像
docker image prune -a

# 清理未使用的容器
docker container prune

# 清理未使用的卷
docker volume prune
```

---

## 🔍 故障排查

### 服务无法访问

**1. 检查服务状态:**
```bash
docker-compose ps
```

**2. 检查防火墙:**
```bash
sudo ufw status        # Ubuntu/Debian
sudo firewall-cmd --list-all  # CentOS/RHEL
```

**3. 检查端口占用:**
```bash
sudo netstat -tlnp | grep -E '80|8000|8501'
```

**4. 检查日志:**
```bash
docker-compose logs backend
docker-compose logs frontend
docker-compose logs nginx
```

### 容器启动失败

**1. 查看详细日志:**
```bash
docker-compose logs <service-name>
```

**2. 检查磁盘空间:**
```bash
df -h
```

**3. 重新构建镜像:**
```bash
docker-compose build --no-cache <service-name>
```

### API 调用失败

**1. 检查后端服务:**
```bash
curl http://localhost:8000/health
```

**2. 检查环境变量:**
```bash
docker-compose exec backend env | grep DASHSCOPE
```

**3. 检查数据库:**
```bash
docker-compose exec backend ls -la data/
```

### 性能优化

**增加内存:**
```bash
# 编辑 docker-compose.yml
# 添加内存限制
services:
  backend:
    mem_limit: 2g
```

**调整 Worker 数量:**
```bash
# 编辑 docker-compose.yml
command: >
  sh -c "python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --workers 4"
```

---

## 📞 支持

如有问题，请查看：
- 项目仓库: [GitHub Issues]
- API 文档: `http://your-server-ip:8000/docs`
- 系统日志: `docker-compose logs`

---

## 🔐 安全建议

1. **修改默认端口**: 修改 docker-compose.yml 中的端口映射
2. **启用 HTTPS**: 使用 SSL 证书保护数据传输
3. **限制访问**: 配置 Nginx IP 白名单
4. **定期备份**: 设置定时任务备份数据库
5. **更新依赖**: 定期更新 Docker 镜像和系统安全补丁

---

**部署完成后访问地址:**
- 前端: `http://your-server-ip` 或 `http://your-domain.com`
- 后端 API: `http://your-server-ip:8000/api/`
- API 文档: `http://your-server-ip:8000/docs`
