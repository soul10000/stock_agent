# AI股票智能体系统

基于通义千问AI的股票投资智能助手，帮助管理和分析股票研究笔记。

## 功能特性

- 📊 **基本面管理**: 输入研究内容，AI自动整理为结构化格式
- 🏷️ **概念管理**: 上传Excel/图片表格，自动识别并关联概念
- 📈 **操作逻辑**: 记录每只股票的操作策略和方法论
- 🤖 **智能对话**: 基于你的笔记进行智能问答

## 技术栈

- **后端**: FastAPI + SQLAlchemy
- **前端**: Streamlit
- **AI模型**: 通义千问 (dashscope)
- **向量数据库**: ChromaDB
- **结构化存储**: SQLite

## 安装

### 1. 克隆或下载项目

```bash
cd stock_agent
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置环境变量

复制 `.env.example` 为 `.env` 并配置你的通义千问API密钥：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
DASHSCOPE_API_KEY=your_api_key_here
```

获取API密钥: https://dashscope.console.aliyun.com/apiKey

## 使用方法

### 方式一：分别启动后端和前端

**启动后端API服务：**
```bash
python -m backend.main
```

**启动前端界面：**
```bash
streamlit run frontend/streamlit_app.py
```

### 方式二：使用启动脚本

Windows:
```bash
start.bat
```

Linux/Mac:
```bash
bash start.sh
```

## 使用指南

### 1. 添加基本面信息

1. 进入"基本面管理"页面
2. 输入股票代码和名称
3. 粘贴你的研究内容
4. 点击"提交分析"，AI会自动整理为结构化格式

### 2. 上传概念表格

1. 进入"概念管理"页面
2. 上传Excel或图片格式的概念表格
3. 系统会自动识别并关联概念

### 3. 记录操作逻辑

1. 进入"操作逻辑"页面
2. 输入股票代码和你的操作策略
3. AI会提取关键要点和方法论

### 4. 智能对话

1. 进入"智能体对话"页面
2. 询问任何关于你股票的问题
3. AI会基于你的笔记给出回答

## 项目结构

```
stock_agent/
├── backend/              # 后端代码
│   ├── main.py          # FastAPI入口
│   ├── config.py        # 配置文件
│   ├── models/          # 数据模型
│   ├── services/        # 业务服务
│   ├── database/        # 数据库操作
│   └── utils/           # 工具函数
├── frontend/            # 前端代码
│   └── streamlit_app.py # Streamlit界面
├── data/                # 数据目录
├── uploads/             # 上传文件目录
├── requirements.txt     # 依赖清单
├── .env.example        # 环境变量示例
└── README.md           # 说明文档
```

## API文档

启动后端服务后访问：http://localhost:8000/docs

## 注意事项

1. 首次使用需要配置通义千问API密钥
2. 数据存储在本地 `data` 目录
3. 上传的文件保存在 `uploads` 目录
4. 向量数据库自动持久化

## 常见问题

**Q: 通义千问API调用失败？**
A: 检查 `.env` 文件中的API密钥是否正确

**Q: 表格识别不准确？**
A: 确保表格格式清晰，第一行是表头

**Q: 如何备份数据？**
A: 复制 `data` 文件夹即可备份所有数据

## License

MIT
