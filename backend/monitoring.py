"""
监控与运维模块
提供Prometheus指标收集和AI服务健康监控
"""
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from fastapi import APIRouter, Response, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
import time
import logging
from typing import Dict, Any

from database import get_db
from redis_client import redis_client
from auth import get_current_user
from models import User, APIKey
from ai_adapters import AIServiceFactory
from encryption_service import EncryptionService

logger = logging.getLogger(__name__)

# Prometheus指标定义
# HTTP请求指标
http_requests_total = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

http_request_duration_seconds = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration in seconds',
    ['method', 'endpoint']
)

# AI服务调用指标
ai_requests_total = Counter(
    'ai_requests_total',
    'Total AI service requests',
    ['provider', 'function_type', 'status']
)

ai_request_duration_seconds = Histogram(
    'ai_request_duration_seconds',
    'AI request duration in seconds',
    ['provider', 'function_type']
)

ai_token_usage_total = Counter(
    'ai_token_usage_total',
    'Total AI tokens used',
    ['provider', 'function_type']
)

# 数据库指标
db_connections_active = Gauge(
    'db_connections_active',
    'Number of active database connections'
)

db_query_duration_seconds = Histogram(
    'db_query_duration_seconds',
    'Database query duration in seconds',
    ['query_type']
)

# Redis指标
redis_operations_total = Counter(
    'redis_operations_total',
    'Total Redis operations',
    ['operation', 'status']
)

# 业务指标
users_total = Gauge('users_total', 'Total number of users', ['role'])
classes_total = Gauge('classes_total', 'Total number of classes')
poetry_total = Gauge('poetry_total', 'Total number of poetry entries')
quizzes_total = Gauge('quizzes_total', 'Total number of quizzes')
celery_tasks_total = Counter(
    'celery_tasks_total',
    'Total Celery tasks',
    ['task_name', 'status']
)

# 创建路由
router = APIRouter()


@router.get("/metrics")
async def metrics():
    """Prometheus指标端点"""
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )


@router.get("/api/v1/monitoring/health/detailed", tags=["Monitoring"])
async def detailed_health_check(db: Session = Depends(get_db)):
    """
    详细健康检查
    检查数据库、Redis、文件系统等组件的健康状态
    """
    health_status = {
        "status": "healthy",
        "timestamp": time.time(),
        "components": {}
    }
    
    # 检查数据库
    try:
        start_time = time.time()
        db.execute(text("SELECT 1"))
        db_latency = time.time() - start_time
        health_status["components"]["database"] = {
            "status": "healthy",
            "latency_ms": round(db_latency * 1000, 2)
        }
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        health_status["components"]["database"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        health_status["status"] = "unhealthy"
    
    # 检查Redis
    try:
        start_time = time.time()
        redis_client.ping()
        redis_latency = time.time() - start_time
        health_status["components"]["redis"] = {
            "status": "healthy",
            "latency_ms": round(redis_latency * 1000, 2)
        }
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        health_status["components"]["redis"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        health_status["status"] = "degraded"
    
    # 检查文件系统
    try:
        import os
        upload_dir = "uploads"
        if os.path.exists(upload_dir) and os.access(upload_dir, os.W_OK):
            health_status["components"]["filesystem"] = {
                "status": "healthy",
                "upload_dir": upload_dir
            }
        else:
            health_status["components"]["filesystem"] = {
                "status": "unhealthy",
                "error": "Upload directory not writable"
            }
            health_status["status"] = "degraded"
    except Exception as e:
        logger.error(f"Filesystem health check failed: {e}")
        health_status["components"]["filesystem"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        health_status["status"] = "degraded"
    
    return health_status


@router.get("/api/v1/monitoring/ai-services", tags=["Monitoring"])
async def ai_services_health(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    AI服务健康监控
    检查用户配置的所有AI服务的可用性
    """
    # 查询用户的所有API密钥
    api_keys = db.query(APIKey).filter(
        APIKey.user_id == current_user.id
    ).all()
    
    if not api_keys:
        return {
            "status": "no_keys_configured",
            "message": "未配置任何AI服务密钥",
            "services": []
        }
    
    encryption_service = EncryptionService()
    services_status = []
    
    for key in api_keys:
        service_info = {
            "id": str(key.id),
            "provider": key.provider,
            "function_type": key.function_type,
            "name": key.name,
            "is_active": key.is_active,
            "status": "unknown"
        }
        
        # 只检查激活的密钥
        if key.is_active:
            try:
                # 解密密钥
                decrypted_key = encryption_service.decrypt(key.encrypted_key)
                
                # 创建适配器
                adapter = AIServiceFactory.create_adapter(
                    key.provider,
                    decrypted_key
                )
                
                # 验证密钥
                start_time = time.time()
                is_valid = adapter.validate_api_key(decrypted_key)
                latency = time.time() - start_time
                
                if is_valid:
                    service_info["status"] = "healthy"
                    service_info["latency_ms"] = round(latency * 1000, 2)
                else:
                    service_info["status"] = "invalid_key"
                    
            except Exception as e:
                logger.error(f"AI service health check failed for {key.provider}: {e}")
                service_info["status"] = "unhealthy"
                service_info["error"] = str(e)
        
        services_status.append(service_info)
    
    # 判断整体状态
    active_services = [s for s in services_status if s["is_active"]]
    if not active_services:
        overall_status = "no_active_keys"
    elif all(s["status"] == "healthy" for s in active_services):
        overall_status = "healthy"
    elif any(s["status"] == "healthy" for s in active_services):
        overall_status = "degraded"
    else:
        overall_status = "unhealthy"
    
    return {
        "status": overall_status,
        "total_keys": len(api_keys),
        "active_keys": len(active_services),
        "services": services_status
    }


@router.get("/api/v1/monitoring/stats", tags=["Monitoring"])
async def system_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    系统统计信息
    提供系统运行的关键指标
    """
    from models import Class, Poetry, Quiz, QuizRecord
    
    try:
        stats = {
            "users": {
                "total": db.query(User).count(),
                "teachers": db.query(User).filter(User.role == "teacher").count(),
                "students": db.query(User).filter(User.role == "student").count(),
                "admins": db.query(User).filter(User.role == "admin").count()
            },
            "classes": {
                "total": db.query(Class).count()
            },
            "poetry": {
                "total": db.query(Poetry).count()
            },
            "quizzes": {
                "total": db.query(Quiz).count(),
                "completed": db.query(QuizRecord).count()
            }
        }
        
        # 更新Prometheus指标
        users_total.labels(role="teacher").set(stats["users"]["teachers"])
        users_total.labels(role="student").set(stats["users"]["students"])
        users_total.labels(role="admin").set(stats["users"]["admins"])
        classes_total.set(stats["classes"]["total"])
        poetry_total.set(stats["poetry"]["total"])
        quizzes_total.set(stats["quizzes"]["total"])
        
        return stats
        
    except Exception as e:
        logger.error(f"Failed to get system stats: {e}")
        raise


def record_http_request(method: str, endpoint: str, status: int, duration: float):
    """记录HTTP请求指标"""
    http_requests_total.labels(method=method, endpoint=endpoint, status=status).inc()
    http_request_duration_seconds.labels(method=method, endpoint=endpoint).observe(duration)


def record_ai_request(provider: str, function_type: str, status: str, 
                     duration: float, tokens: int = 0):
    """记录AI请求指标"""
    ai_requests_total.labels(
        provider=provider,
        function_type=function_type,
        status=status
    ).inc()
    ai_request_duration_seconds.labels(
        provider=provider,
        function_type=function_type
    ).observe(duration)
    if tokens > 0:
        ai_token_usage_total.labels(
            provider=provider,
            function_type=function_type
        ).inc(tokens)


def record_redis_operation(operation: str, status: str):
    """记录Redis操作指标"""
    redis_operations_total.labels(operation=operation, status=status).inc()


def record_celery_task(task_name: str, status: str):
    """记录Celery任务指标"""
    celery_tasks_total.labels(task_name=task_name, status=status).inc()
