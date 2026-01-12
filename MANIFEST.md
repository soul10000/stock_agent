# AI Stock Agent - 部署包文件清单

本文档列出了服务器部署包中包含的所有文件。

## 📦 完整文件清单

### 核心应用文件

| 路径 | 说明 | 必需 |
|------|------|------|
| `backend/` | 后端服务目录 | ✅ 是 |
| `backend/main.py` | FastAPI 主入口 | ✅ 是 |
| `backend/config.py` | 配置管理 | ✅ 是 |
| `backend/models/` | 数据模型 | ✅ 是 |
| `backend/services/` | 业务服务 | ✅ 是 |
| `backend/database/` | 数据库操作 | ✅ 是 |
| `frontend/` | 前端服务目录 | ✅ 是 |
| `frontend/streamlit_app.py` | Streamlit 主应用 | ✅ 是 |
| `requirements.txt` | Python 依赖清单 | ✅ 是 |

### Docker 配置文件

| 路径 | 说明 | 必需 |
|------|------|------|
| `Dockerfile` | Docker 镜像配置 | ✅ 是 |
| `.dockerignore` | Docker 构建忽略 | ✅ 是 |
| `docker-compose.windows.yml` | Windows Docker Compose | ✅ 是 |

### 环境配置

| 路径 | 说明 | 必需 |
|------|------|------|
| `.env.example` | 环境变量模板 | ✅ 是 |
| `.gitignore` | Git 忽略规则 | ⚪ 可选 |

### Windows 部署脚本

| 路径 | 说明 | 必需 |
|------|------|------|
| `deploy-windows.ps1` | Windows 一键部署脚本 | ✅ 是 |
| `install-service.ps1` | Windows 服务安装脚本 | ⚪ 可选 |
| `start.ps1` | 快速启动脚本 | ✅ 是 |
| `DEPLOY_WINDOWS.md` | Windows 部署文档 | ✅ 是 |

### IIS 配置文件

| 路径 | 说明 | 必需 |
|------|------|------|
| `iis/install-iis.ps1` | IIS 安装脚本 | ⚪ 可选 |
| `iis/web.config` | IIS 网站配置 | ⚪ 可选 |

### Nginx 配置文件

| 路径 | 说明 | 必需 |
|------|------|------|
| `nginx/nginx.conf` | Nginx 主配置 | ⚪ 可选 |
| `nginx/conf.d/ai-stock.conf` | 站点配置 | ⚪ 可选 |

### 数据目录（空目录）

| 路径 | 说明 | 必需 |
|------|------|------|
| `data/` | 数据存储目录 | ✅ 是 |
| `uploads/` | 文件上传目录 | ✅ 是 |
| `logs/` | 日志目录 | ✅ 是 |
| `nginx/ssl/` | SSL 证书目录 | ⚪ 可选 |
| `nginx/logs/` | Nginx 日志目录 | ⚪ 可选 |

### 文档文件

| 路径 | 说明 | 必需 |
|------|------|------|
| `README.md` | 部署包说明 | ✅ 是 |
| `MANIFEST.md` | 本文件 | ⚪ 可选 |

## 📊 文件统计

```
必需文件: 15 个
可选文件: 8 个
预计大小: 50-100 MB（压缩后）
```

## 🚀 最小部署方案

如果只需要基本功能，只需包含以下文件：

```
最小部署包:
├── backend/
├── frontend/
├── requirements.txt
├── Dockerfile
├── .env.example
├── docker-compose.windows.yml
├── deploy-windows.ps1
├── start.ps1
├── README.md
└── data/, uploads/, logs/（空目录）
```

## 📋 完整部署方案

包含所有功能的完整部署包：

```
完整部署包 = 最小部署包 + 以下文件:
├── install-service.ps1        # Windows 服务
├── iis/install-iis.ps1        # IIS 安装
├── iis/web.config             # IIS 配置
├── nginx/nginx.conf           # Nginx 配置
├── nginx/conf.d/ai-stock.conf # 站点配置
├── DEPLOY_WINDOWS.md          # 详细文档
└── nginx/ssl/, nginx/logs/    # SSL 和日志目录
```

## ✅ 文件完整性检查

部署后请检查以下文件是否存在：

```powershell
# 检查核心文件
Test-Path backend\main.py        # 应为 True
Test-Path frontend\streamlit_app.py  # 应为 True
Test-Path Dockerfile             # 应为 True
Test-Path docker-compose.windows.yml  # 应为 True
Test-Path deploy-windows.ps1     # 应为 True

# 检查配置文件
Test-Path .env.example           # 应为 True
Test-Path requirements.txt       # 应为 True
```

## 📝 注意事项

1. **不要包含的文件**：
   - `.env` - 包含敏感信息，应手动创建
   - `data/*.db` - 数据库文件，会自动生成
   - `__pycache__/` - Python 缓存，会自动生成
   - `.git/` - Git 仓库信息

2. **需要手动配置**：
   - 复制 `.env.example` 为 `.env`
   - 在 `.env` 中填入 `DASHSCOPE_API_KEY`

3. **权限要求**：
   - 部署脚本需要管理员权限
   - 数据目录需要写入权限

---

**版本**: 1.0.0
**更新日期**: 2024
