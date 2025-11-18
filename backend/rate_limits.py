"""
速率限制配置模块
定义不同API端点的速率限制规则
"""
from slowapi import Limiter
from slowapi.util import get_remote_address
import os

# 设置环境变量编码（避免读取.env文件）
os.environ.setdefault('SLOWAPI_ENABLED', 'true')

# 创建限流器实例（不自动读取.env文件）
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[],
    enabled=True,
    storage_uri=None,  # 不使用持久化存储
    config_filename=None  # 明确禁用.env文件读取
)

# 速率限制规则定义
class RateLimits:
    """速率限制规则"""
    
    # 认证相关
    AUTH_LOGIN = "5/minute"  # 登录：每分钟5次
    AUTH_REGISTER = "5/minute"  # 注册：每分钟5次
    AUTH_PASSWORD_CHANGE = "3/minute"  # 修改密码：每分钟3次
    
    # AI生成相关
    AI_GENERATE_MATERIAL = "10/hour"  # 生成教学材料：每小时10次
    AI_GENERATE_EXERCISE = "10/hour"  # 生成练习题：每小时10次
    AI_GENERATE_COURSE = "5/hour"  # 生成课程设计：每小时5次
    AI_ANALYZE_SYLLABUS = "5/hour"  # 分析大纲：每小时5次
    
    # 图像生成相关
    IMAGE_GENERATE = "10/hour"  # 图像生成：每小时10次（学生）
    IMAGE_GENERATE_TEACHER = "30/hour"  # 图像生成：每小时30次（教师）
    IMAGE_REGENERATE = "20/hour"  # 图像再生成：每小时20次
    IMAGE_REFINE = "30/hour"  # 图像微调：每小时30次
    IMAGE_INPAINT = "15/hour"  # 图像局部重绘：每小时15次
    
    # 文件上传相关
    FILE_UPLOAD = "20/hour"  # 文件上传：每小时20次
    
    # 测验相关
    QUIZ_CREATE = "30/hour"  # 创建测验：每小时30次
    QUIZ_SUBMIT = "50/hour"  # 提交测验：每小时50次
    
    # 通用API
    API_DEFAULT = "100/minute"  # 默认限制：每分钟100次
    API_STRICT = "30/minute"  # 严格限制：每分钟30次
