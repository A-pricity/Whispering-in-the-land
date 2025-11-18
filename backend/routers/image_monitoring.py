"""
图像生成监控API路由
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime
from uuid import UUID

from database import get_db
from auth import get_current_user, require_admin
from models import User, ServiceProvider
from image_monitoring_service import ImageMonitoringService

router = APIRouter(prefix="/api/image-monitoring", tags=["image-monitoring"])


@router.get("/success-rate")
def get_success_rate(
    hours: int = Query(24, ge=1, le=168),  # 1小时到7天
    provider: Optional[ServiceProvider] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取图像生成成功率统计
    
    Args:
        hours: 统计时间范围（小时）
        provider: 服务提供商过滤
    """
    monitoring_service = ImageMonitoringService(db)
    
    # 普通用户只能查看自己的统计
    user_id = None if current_user.role.value == 'admin' else current_user.id
    
    return monitoring_service.get_generation_success_rate(
        hours=hours,
        provider=provider,
        user_id=user_id
    )


@router.get("/success-rate/trend")
def get_success_rate_trend(
    days: int = Query(7, ge=1, le=30),
    interval_hours: int = Query(1, ge=1, le=24),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    获取成功率趋势数据（仅管理员）
    
    Args:
        days: 统计天数
        interval_hours: 时间间隔（小时）
    """
    monitoring_service = ImageMonitoringService(db)
    return monitoring_service.get_success_rate_trend(days, interval_hours)


@router.get("/generation-time")
def get_generation_time_stats(
    hours: int = Query(24, ge=1, le=168),
    provider: Optional[ServiceProvider] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取图像生成时间统计
    
    Args:
        hours: 统计时间范围（小时）
        provider: 服务提供商过滤
    """
    monitoring_service = ImageMonitoringService(db)
    return monitoring_service.get_generation_time_stats(hours, provider)


@router.get("/error-analysis")
def get_error_analysis(
    hours: int = Query(24, ge=1, le=168),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    获取错误率分析（仅管理员）
    
    Args:
        hours: 统计时间范围（小时）
    """
    monitoring_service = ImageMonitoringService(db)
    return monitoring_service.get_error_rate_analysis(hours)


@router.get("/api-usage")
def get_api_usage_stats(
    days: int = Query(30, ge=1, le=90),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取API使用量统计
    
    Args:
        days: 统计天数
    """
    monitoring_service = ImageMonitoringService(db)
    
    # 普通用户只能查看自己的统计
    user_id = None if current_user.role.value == 'admin' else current_user.id
    
    return monitoring_service.get_api_usage_stats(days, user_id)


@router.get("/system-performance")
def get_system_performance(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    获取系统性能指标（仅管理员）
    """
    monitoring_service = ImageMonitoringService(db)
    return monitoring_service.get_system_performance_metrics()


@router.get("/report")
def get_monitoring_report(
    hours: int = Query(24, ge=1, le=168),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    获取综合监控报告（仅管理员）
    
    Args:
        hours: 报告时间范围（小时）
    """
    monitoring_service = ImageMonitoringService(db)
    return monitoring_service.generate_monitoring_report(hours)


@router.get("/user-stats")
def get_user_generation_stats(
    days: int = Query(30, ge=1, le=90),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取用户个人图像生成统计
    
    Args:
        days: 统计天数
    """
    from image_generation_service import ImageGenerationService
    
    service = ImageGenerationService(db)
    return service.get_user_generation_stats(current_user.id, days)


@router.get("/health-check")
def health_check(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    健康检查端点
    """
    monitoring_service = ImageMonitoringService(db)
    
    try:
        # 检查基本功能
        system_metrics = monitoring_service.get_system_performance_metrics()
        
        # 简单的健康状态评估
        health_status = "healthy"
        issues = []
        
        # 检查Redis
        if not system_metrics.get('redis'):
            health_status = "unhealthy"
            issues.append("Redis connection failed")
        
        # 检查Celery
        celery_stats = system_metrics.get('celery', {})
        if not celery_stats.get('workers'):
            health_status = "degraded"
            issues.append("No Celery workers available")
        
        return {
            "status": health_status,
            "timestamp": datetime.utcnow().isoformat(),
            "issues": issues,
            "system_metrics": system_metrics
        }
        
    except Exception as e:
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "issues": [str(e)],
            "system_metrics": {}
        }


# 管理员专用的详细统计端点
@router.get("/admin/detailed-stats")
def get_detailed_admin_stats(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    获取详细的管理员统计信息
    """
    monitoring_service = ImageMonitoringService(db)
    
    # 收集多个时间范围的统计
    stats = {
        "last_hour": monitoring_service.get_generation_success_rate(hours=1),
        "last_24_hours": monitoring_service.get_generation_success_rate(hours=24),
        "last_week": monitoring_service.get_generation_success_rate(hours=168),
        "generation_times": monitoring_service.get_generation_time_stats(hours=24),
        "error_analysis": monitoring_service.get_error_rate_analysis(hours=24),
        "api_usage_week": monitoring_service.get_api_usage_stats(days=7),
        "api_usage_month": monitoring_service.get_api_usage_stats(days=30),
        "system_performance": monitoring_service.get_system_performance_metrics()
    }
    
    return stats


@router.get("/admin/provider-comparison")
def get_provider_comparison(
    hours: int = Query(24, ge=1, le=168),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    获取不同服务提供商的对比统计
    """
    monitoring_service = ImageMonitoringService(db)
    
    providers = [ServiceProvider.MODELSCOPE, ServiceProvider.ZHIPU, ServiceProvider.OPENAI]
    comparison = {}
    
    for provider in providers:
        comparison[provider.value] = {
            "success_rate": monitoring_service.get_generation_success_rate(
                hours=hours, provider=provider
            ),
            "generation_time": monitoring_service.get_generation_time_stats(
                hours=hours, provider=provider
            )
        }
    
    return {
        "comparison": comparison,
        "time_range_hours": hours,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.post("/admin/clear-cache")
def clear_monitoring_cache(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    清除监控缓存（仅管理员）
    """
    monitoring_service = ImageMonitoringService(db)
    
    try:
        # 清除监控相关的缓存
        cache_patterns = [
            "generation_success_rate:*",
            "success_rate_trend:*",
            "generation_time_stats:*",
            "error_rate_analysis:*",
            "api_usage_stats:*",
            "system_performance_metrics",
            "monitoring_report:*"
        ]
        
        cleared_count = 0
        for pattern in cache_patterns:
            count = monitoring_service.cache.delete_pattern(pattern)
            cleared_count += count
        
        return {
            "message": f"Cleared {cleared_count} monitoring cache entries",
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to clear cache: {str(e)}")