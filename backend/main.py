"""
FastAPI主应用
"""
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import logging
from logging.handlers import RotatingFileHandler
import uuid
import time

from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from config import settings
from database import engine, Base
from redis_client import test_redis_connection
from rate_limits import limiter

# 配置日志
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        RotatingFileHandler(
            settings.LOG_FILE,
            maxBytes=settings.LOG_MAX_BYTES,
            backupCount=settings.LOG_BACKUP_COUNT
        ),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


# 应用生命周期管理
@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用启动和关闭时的操作"""
    # 启动时
    logger.info("Starting application...")
    
    # 测试数据库连接
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database connection successful")
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
    
    # 测试Redis连接
    if test_redis_connection():
        logger.info("Redis connection successful")
    else:
        logger.warning("Redis connection failed")
    
    # 启动Redis订阅器
    from redis_subscriber import start_redis_subscriber, stop_redis_subscriber
    import asyncio
    
    # 在后台任务中启动订阅器
    subscriber_task = asyncio.create_task(start_redis_subscriber())
    logger.info("Redis subscriber task created")
    
    yield
    
    # 关闭时
    logger.info("Shutting down application...")
    
    # 停止Redis订阅器
    await stop_redis_subscriber()
    logger.info("Redis subscriber stopped")


# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="诗词里的山河古诗文AI教辅备课平台API",
    lifespan=lifespan
)

# 配置速率限制
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# 配置CORS（安全配置）
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
    max_age=settings.CORS_MAX_AGE,
)

# 挂载静态文件目录（用于提供上传的文件）
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")


# 请求体大小限制中间件
@app.middleware("http")
async def limit_request_body_size(request: Request, call_next):
    """限制请求体大小"""
    # 跳过 OPTIONS 请求（CORS 预检）
    if request.method == "OPTIONS":
        # 直接返回成功响应，不需要调用 call_next
        return JSONResponse(
            content={},
            status_code=200,
            headers={
                "Access-Control-Allow-Origin": request.headers.get("origin", "*"),
                "Access-Control-Allow-Methods": ", ".join(settings.CORS_ALLOW_METHODS),
                "Access-Control-Allow-Headers": ", ".join(settings.CORS_ALLOW_HEADERS),
                "Access-Control-Allow-Credentials": str(settings.CORS_ALLOW_CREDENTIALS).lower(),
                "Access-Control-Max-Age": str(settings.CORS_MAX_AGE),
            }
        )
    
    content_length = request.headers.get("content-length")
    
    if content_length:
        content_length = int(content_length)
        # 对于文件上传，使用更大的限制
        if request.url.path.endswith("/upload"):
            max_size = settings.MAX_UPLOAD_SIZE
        else:
            max_size = settings.MAX_REQUEST_BODY_SIZE
        
        if content_length > max_size:
            return JSONResponse(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                content={
                    "error": {
                        "code": "REQUEST_TOO_LARGE",
                        "message": f"请求体过大，最大允许{max_size // 1024 // 1024}MB"
                    }
                }
            )
    
    response = await call_next(request)
    return response


# 请求ID和安全头中间件
@app.middleware("http")
async def add_request_id_and_security_headers(request: Request, call_next):
    """为每个请求添加唯一ID和安全响应头"""
    # OPTIONS 请求已在前面的中间件处理，这里不应该到达
    # 但为了安全起见，仍然添加检查
    if request.method == "OPTIONS":
        return await call_next(request)
    
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    
    # 记录请求开始
    start_time = time.time()
    
    response = await call_next(request)
    
    # 计算请求耗时
    process_time = time.time() - start_time
    
    # 添加响应头
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time"] = str(process_time)
    
    # 添加安全响应头（OPTIONS 请求不需要这些安全头）
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    
    # 记录请求日志
    logger.info(
        f"Request: {request.method} {request.url.path} "
        f"Status: {response.status_code} "
        f"Time: {process_time:.3f}s "
        f"RequestID: {request_id}"
    )
    
    return response


# 错误码定义
class ErrorCode:
    """错误码"""
    # 认证错误 (1xxx)
    UNAUTHORIZED = "1001"
    INVALID_TOKEN = "1002"
    TOKEN_EXPIRED = "1003"
    INSUFFICIENT_PERMISSION = "1004"
    
    # 验证错误 (2xxx)
    VALIDATION_ERROR = "2001"
    INVALID_INPUT = "2002"
    DUPLICATE_ENTRY = "2003"
    
    # 资源错误 (3xxx)
    RESOURCE_NOT_FOUND = "3001"
    RESOURCE_ALREADY_EXISTS = "3002"
    RESOURCE_CONFLICT = "3003"
    
    # AI服务错误 (4xxx)
    AI_SERVICE_ERROR = "4001"
    API_KEY_INVALID = "4002"
    API_KEY_NOT_CONFIGURED = "4003"
    AI_QUOTA_EXCEEDED = "4004"
    
    # 业务逻辑错误 (5xxx)
    CLASS_FULL = "5001"
    ALREADY_IN_CLASS = "5002"
    QUIZ_ALREADY_SUBMITTED = "5003"
    
    # 系统错误 (9xxx)
    INTERNAL_ERROR = "9001"
    DATABASE_ERROR = "9002"
    TASK_QUEUE_ERROR = "9003"


# 异常处理器
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """处理请求验证错误"""
    # 记录详细的验证错误
    logger.error(f"Validation error for {request.method} {request.url.path}")
    logger.error(f"Validation errors: {exc.errors()}")
    
    # 尝试获取请求体
    try:
        body = await request.body()
        logger.error(f"Request body: {body.decode('utf-8')}")
    except:
        pass
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": {
                "code": ErrorCode.VALIDATION_ERROR,
                "message": "请求参数验证失败",
                "details": exc.errors()
            },
            "detail": exc.errors(),  # 添加detail字段以兼容前端
            "request_id": request.state.request_id
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """处理通用异常"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "code": ErrorCode.INTERNAL_ERROR,
                "message": "服务器内部错误",
                "details": str(exc) if settings.DEBUG else None
            },
            "request_id": request.state.request_id
        }
    )


# 全局 OPTIONS 处理器已在中间件中处理，此处不再需要


# 健康检查端点
@app.get("/health", tags=["Health"])
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION
    }


@app.get("/", tags=["Root"])
async def root():
    """根路径"""
    return {
        "message": "欢迎使用诗词里的山河古诗文AI教辅备课平台API",
        "version": settings.APP_VERSION,
        "docs": "/docs"
    }


# 导入路由
from routers import (
    auth_router,
    admin_router,
    api_keys_router,
    classes_router,
    syllabus_router,
    poetry_router,
    poetry_images_router,
    teaching_materials_router,
    exercises_router,
    course_designs_router,
    quizzes_router,
    wrong_questions_router,
    websocket_router,
    ai_tasks_router,
    achievements_router,
    cache_router
)
from monitoring import router as monitoring_router

app.include_router(auth_router.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(admin_router.router, prefix="/api/v1/admin", tags=["Admin"])
app.include_router(api_keys_router.router, prefix="/api/v1/api-keys", tags=["API Keys"])
app.include_router(classes_router.router, prefix="/api/v1/classes", tags=["Classes"])
app.include_router(syllabus_router.router, prefix="/api/v1/syllabi", tags=["Syllabi"])
app.include_router(poetry_router.router, prefix="/api/v1/poetry", tags=["Poetry"])
app.include_router(poetry_images_router.router, prefix="/api/v1", tags=["Poetry Images"])
app.include_router(teaching_materials_router.router)
app.include_router(exercises_router.router)
app.include_router(course_designs_router.router)
app.include_router(quizzes_router.router)
app.include_router(wrong_questions_router.router)
app.include_router(websocket_router.router, prefix="/api/v1", tags=["WebSocket"])
app.include_router(ai_tasks_router.router, tags=["AI Tasks"])
app.include_router(achievements_router.router, prefix="/api/v1", tags=["Achievements"])
app.include_router(cache_router.router, tags=["Cache Management"])
app.include_router(monitoring_router, tags=["Monitoring"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG
    )
