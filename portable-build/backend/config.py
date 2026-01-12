"""
配置管理模块
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 项目根目录
BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    """应用配置"""

    # 通义千问API
    dashscope_api_key: str = os.getenv("DASHSCOPE_API_KEY", "")

    # 数据库配置
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./data/stock_agent.db")

    # ChromaDB配置
    chroma_persist_dir: str = os.getenv("CHROMA_PERSIST_DIR", "./data/chroma_db")

    # 上传目录
    upload_dir: str = os.getenv("UPLOAD_DIR", "./uploads")

    # 服务端口
    backend_port: int = int(os.getenv("BACKEND_PORT", "8000"))
    frontend_port: int = int(os.getenv("FRONTEND_PORT", "8501"))

    # AI模型配置
    qwen_model: str = "qwen-turbo"
    qwen_embedding_model: str = "text-embedding-v2"

    class Config:
        env_file = ".env"

# 创建全局配置实例
settings = Settings()

# 确保必要的目录存在
def ensure_directories():
    """确保必要的目录存在"""
    directories = [
        settings.upload_dir,
        settings.chroma_persist_dir,
        BASE_DIR / "data"
    ]
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)

ensure_directories()
