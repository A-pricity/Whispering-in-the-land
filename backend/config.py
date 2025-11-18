"""
配置管理模块
"""
from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    """应用配置"""
    
    # 应用基础配置
    APP_NAME: str = "诗词里的山河古诗文AI教辅备课平台"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # 数据库配置
    DATABASE_URL: str
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 40
    DB_POOL_RECYCLE: int = 3600
    
    # Redis配置
    REDIS_URL: str
    REDIS_MAX_CONNECTIONS: int = 50
    
    # JWT配置
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440  # 24小时
    
    # CORS配置
    CORS_ORIGINS: List[str] = ["http://localhost:8080", "http://localhost:3000", "http://localhost:5173"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: List[str] = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
    CORS_ALLOW_HEADERS: List[str] = ["*"]
    CORS_MAX_AGE: int = 600  # 10分钟
    
    # 文件上传配置
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE: int = 52428800  # 50MB
    ALLOWED_EXTENSIONS: List[str] = [".docx", ".pdf", ".md", ".txt"]
    
    # 安全配置
    MAX_REQUEST_BODY_SIZE: int = 10485760  # 10MB for regular requests
    ENABLE_CONTENT_SECURITY: bool = True  # 启用内容安全检查
    ENABLE_FILE_CONTENT_VALIDATION: bool = False  # 文件内容验证（需要python-magic）
    
    # 加密配置 (使用 python backend/generate_encryption_key.py 生成新密钥)
    ENCRYPTION_KEY: str
    
    # Celery配置
    CELERY_BROKER_URL: str
    CELERY_RESULT_BACKEND: str
    CELERY_TASK_TIME_LIMIT: int = 3600  # 60分钟
    CELERY_TASK_SOFT_TIME_LIMIT: int = 3000  # 50分钟
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/app.log"
    LOG_MAX_BYTES: int = 10485760  # 10MB
    LOG_BACKUP_COUNT: int = 10
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # 忽略额外的环境变量


# 创建全局配置实例
settings = Settings()


# 确保必要的目录存在
def ensure_directories():
    """确保必要的目录存在"""
    directories = [
        settings.UPLOAD_DIR,
        "logs",
        os.path.join(settings.UPLOAD_DIR, "syllabi"),
        os.path.join(settings.UPLOAD_DIR, "avatars"),
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)


ensure_directories()
