"""
缓存管理路由

提供缓存统计、预热和清理接口（仅管理员）
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import logging

from database import get_db
from models import User
from auth import get_current_user, require_admin
from schemas import MessageResponse
from cache_service import cache_service, get_cache_stats
from cache_warmer import CacheWarmer

router = APIRouter(prefix="/api/v1/cache", tags=["Cache Management"])
logger = logging.getLogger(__name__)


@router.get("/stats", response_model=dict)
async def get_cache_statistics(
    current_user: User = Depends(require_admin)
):
    """
    获取缓存统计信息（管理员）
    
    返回缓存命中率、键数量等统计数据
    """
    try:
        stats = get_cache_stats()
        
        logger.info(f"Admin {current_user.username} retrieved cache stats")
        
        return {
            "status": "success",
            "data": stats
        }
        
    except Exception as e:
        logger.error(f"Error getting cache stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取缓存统计失败"
        )


@router.post("/warm", response_model=dict)
async def warm_cache(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    预热缓存（管理员）
    
    预热热点数据到缓存中，提高访问性能
    """
    try:
        warmer = CacheWarmer(db)
        results = warmer.warm_all()
        
        logger.info(f"Admin {current_user.username} triggered cache warming")
        
        return {
            "status": "success",
            "message": "缓存预热完成",
            "data": results
        }
        
    except Exception as e:
        logger.error(f"Error warming cache: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="缓存预热失败"
        )


@router.post("/warm/poetry", response_model=dict)
async def warm_poetry_cache(
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    预热诗词缓存（管理员）
    
    - **limit**: 预热数量（默认100）
    """
    try:
        warmer = CacheWarmer(db)
        count = warmer.warm_popular_poetry(limit)
        
        logger.info(f"Admin {current_user.username} warmed {count} poetry entries")
        
        return {
            "status": "success",
            "message": f"已预热 {count} 条诗词缓存",
            "data": {"count": count}
        }
        
    except Exception as e:
        logger.error(f"Error warming poetry cache: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="诗词缓存预热失败"
        )


@router.post("/warm/users", response_model=dict)
async def warm_users_cache(
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    预热用户缓存（管理员）
    
    - **limit**: 预热数量（默认100）
    """
    try:
        warmer = CacheWarmer(db)
        count = warmer.warm_active_users(limit)
        
        logger.info(f"Admin {current_user.username} warmed {count} user entries")
        
        return {
            "status": "success",
            "message": f"已预热 {count} 条用户缓存",
            "data": {"count": count}
        }
        
    except Exception as e:
        logger.error(f"Error warming users cache: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="用户缓存预热失败"
        )


@router.delete("/clear/poetry/{poetry_id}", response_model=MessageResponse)
async def clear_poetry_cache(
    poetry_id: str,
    current_user: User = Depends(require_admin)
):
    """
    清除指定诗词缓存（管理员）
    
    - **poetry_id**: 诗词ID
    """
    try:
        cache_service.delete_poetry(poetry_id)
        
        logger.info(f"Admin {current_user.username} cleared cache for poetry {poetry_id}")
        
        return MessageResponse(message=f"已清除诗词 {poetry_id} 的缓存")
        
    except Exception as e:
        logger.error(f"Error clearing poetry cache: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="清除诗词缓存失败"
        )


@router.delete("/clear/user/{user_id}", response_model=MessageResponse)
async def clear_user_cache(
    user_id: str,
    current_user: User = Depends(require_admin)
):
    """
    清除指定用户缓存（管理员）
    
    - **user_id**: 用户ID
    """
    try:
        cache_service.delete_user(user_id)
        cache_service.invalidate_poetry_list(user_id)
        cache_service.invalidate_user_achievements(user_id)
        
        logger.info(f"Admin {current_user.username} cleared cache for user {user_id}")
        
        return MessageResponse(message=f"已清除用户 {user_id} 的所有缓存")
        
    except Exception as e:
        logger.error(f"Error clearing user cache: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="清除用户缓存失败"
        )


@router.delete("/clear/pattern", response_model=dict)
async def clear_cache_by_pattern(
    pattern: str,
    current_user: User = Depends(require_admin)
):
    """
    按模式清除缓存（管理员）
    
    - **pattern**: 缓存键模式（支持通配符*）
    
    示例:
    - poetry:* - 清除所有诗词缓存
    - user:* - 清除所有用户缓存
    - poetry_list:* - 清除所有诗词列表缓存
    """
    try:
        count = cache_service.delete_pattern(pattern)
        
        logger.warning(
            f"Admin {current_user.username} cleared {count} cache entries "
            f"matching pattern: {pattern}"
        )
        
        return {
            "status": "success",
            "message": f"已清除 {count} 条匹配的缓存",
            "data": {"count": count, "pattern": pattern}
        }
        
    except Exception as e:
        logger.error(f"Error clearing cache by pattern: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="清除缓存失败"
        )


@router.delete("/clear/all", response_model=MessageResponse)
async def clear_all_cache(
    confirm: bool = False,
    current_user: User = Depends(require_admin)
):
    """
    清空所有缓存（管理员，慎用！）
    
    - **confirm**: 必须设置为true才能执行
    """
    if not confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="必须设置 confirm=true 才能清空所有缓存"
        )
    
    try:
        cache_service.clear_all_cache()
        
        logger.warning(f"Admin {current_user.username} cleared ALL cache!")
        
        return MessageResponse(message="已清空所有缓存")
        
    except Exception as e:
        logger.error(f"Error clearing all cache: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="清空缓存失败"
        )


@router.get("/health", response_model=dict)
async def check_cache_health():
    """
    检查缓存服务健康状态
    
    无需认证，用于监控
    """
    try:
        # 测试Redis连接
        cache_service.redis.ping()
        
        stats = get_cache_stats()
        
        return {
            "status": "healthy",
            "redis_connected": True,
            "stats": stats
        }
        
    except Exception as e:
        logger.error(f"Cache health check failed: {e}")
        return {
            "status": "unhealthy",
            "redis_connected": False,
            "error": str(e)
        }
