# 📦 AI Stock Agent - 便携式部署包制作指南

本指南说明如何制作一个**包含完整 Python 环境**的便携式部署包，可以在任何 Windows 电脑上直接运行，**无需安装 Python**。

---

## 🎯 什么是便携式部署包？

便携式部署包是一个独立的 ZIP 压缩包，包含：
- ✅ 完整的 Python 运行环境
- ✅ 所有必需的 Python 库
- ✅ 项目源代码
- ✅ 一键启动脚本
- ✅ 配置文件模板

**优点：**
- 无需安装 Python
- 无需管理员权限
- 解压即用
- 不污染系统环境
- 适用于 Windows Server 2012+

---

## 🚀 制作步骤

### 第一步：准备环境

确保你的电脑已安装：
- Windows 10 或更高
- PowerShell 5.0 或更高
- 网络连接（用于下载依赖）
- 至少 5GB 可用磁盘空间

### 第二步：运行构建脚本

```powershell
# 1. 进入项目目录
cd C:\Users\Asus\AGYY\stock_agent

# 2. 以管理员身份运行 PowerShell
# 右键点击 PowerShell，选择"以管理员身份运行"

# 3. 运行构建脚本
.\build-portable.ps1
```

### 第三步：等待构建完成

构建过程包括：
1. 下载 Python 嵌入式版本（约 25MB）
2. 安装所有 Python 依赖（约 500MB）
3. 复制项目文件
4. 创建启动脚本
5. 打包成 ZIP 文件

**预计时间：** 10-30 分钟（取决于网络速度）

### 第四步：获取部署包

构建完成后，在项目目录会生成：
```
AI-Stock-Agent-Portable-YYYYMMDD_HHMMSS.zip
```

文件大小约 500MB-1GB。

---

## 📤 部署到服务器

### 方式一：远程桌面（最简单）

1. 远程桌面连接到服务器
2. 将压缩包复制到服务器（粘贴）
3. 解压到目标目录，例如 `C:\AI-Stock-Agent\`

### 方式二：使用 WinSCP

1. 用 WinSCP 连接服务器
2. 上传压缩包
3. 在服务器上解压

### 方式三：命令行

```powershell
# 在服务器上执行
cd C:\
mkdir AI-Stock-Agent
cd AI-Stock-Agent

# 解压（假设压缩包已上传）
Expand-Archive -Path "AI-Stock-Agent-Portable-*.zip" -DestinationPath . -Force
```

---

## 🏃 在服务器上运行

### 第一步：配置环境

```powershell
# 进入目录
cd C:\AI-Stock-Agent

# 复制配置文件
copy .env.example .env

# 编辑配置
notepad .env
```

填入你的 API 密钥：
```env
DASHSCOPE_API_KEY=sk-你的密钥
```

### 第二步：启动服务

双击 `启动.bat` 或在命令行执行：
```powershell
启动.bat
```

### 第三步：访问系统

浏览器打开：
- 前端：`http://localhost:8501`
- 后端：`http://localhost:8000/docs`

---

## 📁 部署包结构

解压后的目录结构：

```
AI-Stock-Agent/
├── 启动.bat           # 一键启动脚本
├── 停止.bat           # 停止服务脚本
├── 检查状态.bat        # 状态检查脚本
├── README.txt         # 使用说明
├── .env.example       # 环境变量模板
├── .env               # 环境变量（需手动创建）
├── python/            # Python 运行环境
│   ├── python.exe     # Python 解释器
│   ├── python3xx.dll  # Python 核心库
│   ├── Lib/           # 标准库
│   └── Scripts/       # 可执行脚本
├── backend/           # 后端代码
├── frontend/          # 前端代码
├── data/              # 数据目录
├── uploads/           # 上传目录
└── logs/              # 日志目录
```

---

## 🔧 故障排查

### 问题 1：启动失败

**检查：**
```powershell
# 查看日志
type logs\backend.log
type logs\frontend.log
```

**常见原因：**
- 端口被占用
- API 密钥未配置
- 防火墙阻止

### 问题 2：无法访问

**检查防火墙：**
```powershell
# 开放端口
New-NetFirewallRule -DisplayName "AI-Backend" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow
New-NetFirewallRule -DisplayName "AI-Frontend" -Direction Inbound -Protocol TCP -LocalPort 8501 -Action Allow
```

### 问题 3：依赖错误

**重建依赖：**
```powershell
cd C:\AI-Stock-Agent
python\python.exe -m pip install --upgrade pip
python\python.exe -m pip install -r requirements.txt --target python\Lib\site-packages
```

---

## 📊 文件大小参考

| 阶段 | 大小 |
|------|------|
| Python 嵌入式版本 | ~25 MB |
| 安装依赖后 | ~500 MB |
| 复制项目文件 | ~50 MB |
| **最终压缩包** | **~300-500 MB** |
| 解压后占用 | **~1-1.5 GB** |

---

## 🎓 高级选项

### 自定义端口

编辑 `启动.bat`，修改端口号：
```batch
REM 后端端口
python\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000

REM 前端端口
python\python.exe -m streamlit run frontend/streamlit_app.py --server.address=0.0.0.0 --server.port=8501
```

### 开机自启

创建任务计划程序任务：
1. 打开"任务计划程序"
2. 创建基本任务
3. 触发器：计算机启动时
4. 操作：启动程序 `C:\AI-Stock-Agent\启动.bat`

### 后台运行

使用 `start /min` 启动最小化窗口：
```batch
start /min "AI Stock Backend" python\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

---

## ✅ 构建成功标志

构建成功后，你应该看到：

```
==============================================
   构建完成！
==============================================

输出文件:
  文件名: AI-Stock-Agent-Portable-20250111_143022.zip
  位置:   C:\Users\Asus\AGYY\stock_agent
  大小:   385.23 MB
```

---

## 📞 获取帮助

- **构建问题**：检查 PowerShell 错误信息
- **运行问题**：查看 `logs\` 目录中的日志文件
- **网络问题**：确保能访问 PyPI 和阿里云服务

---

**祝你制作成功！🎉**
