"""
成就系统路由
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import List, Optional
from uuid import UUID
from datetime import datetime

from database import get_db
from auth import get_current_user
from models import User, Achievement, UserAchievement, UserRole
from schemas_achievements import (
    AchievementCreate,
    AchievementUpdate,
    AchievementResponse,
    UserAchievementResponse,
    AchievementListResponse
)
from achievement_service import AchievementService
from retroactive_unlock_service import RetroactiveUnlockService
from rbac_utils import require_role
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/achievements", tags=["achievements"])


@router.get("", response_model=List[AchievementListResponse])
async def get_achievements(
    include_locked: bool = Query(True, description="是否包含未解锁的成就"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取成就列表
    
    - 返回所有成就及用户的解锁状态
    - 可选择是否包含未解锁的成就
    """
    try:
        service = AchievementService(db)
        achievements = service.get_user_achievements(current_user.id, include_locked)
        return achievements
    except Exception as e:
        logger.error(f"Error fetching achievements for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取成就列表失败"
        )


@router.get("/stats")
async def get_achievement_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取用户成就统计
    
    - 返回总成就数、已解锁数、总积分等统计信息
    """
    try:
        service = AchievementService(db)
        stats = service.get_achievement_stats(current_user.id)
        return stats
    except Exception as e:
        logger.error(f"Error fetching achievement stats for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取成就统计失败"
        )


@router.get("/unlocked", response_model=List[UserAchievementResponse])
async def get_unlocked_achievements(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取用户已解锁的成就
    
    - 仅返回已完全解锁的成就（进度100%）
    """
    try:
        user_achievements = db.query(UserAchievement).filter(
            UserAchievement.user_id == current_user.id,
            UserAchievement.progress == 100
        ).all()
        
        return user_achievements
    except Exception as e:
        logger.error(f"Error fetching unlocked achievements for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取已解锁成就失败"
        )


@router.get("/by-category")
async def get_achievements_by_category(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    按类别获取成就
    
    - 返回按类别分组的成就列表（学习类、教学类、诗词类等）
    """
    try:
        service = AchievementService(db)
        categorized_achievements = service.get_achievements_by_category(current_user.id)
        return categorized_achievements
    except Exception as e:
        logger.error(f"Error fetching achievements by category for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取成就分类失败"
        )


@router.get("/category-stats")
async def get_category_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取各类别成就统计
    
    - 返回各类别（学习、教学、诗词等）的成就统计信息
    - 包括总数、已解锁数、进行中数量、完成率、积分等
    """
    try:
        service = AchievementService(db)
        category_stats = service.get_category_stats(current_user.id)
        return category_stats
    except Exception as e:
        logger.error(f"Error fetching category stats for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取类别统计失败"
        )


@router.get("/progress/{achievement_id}")
async def get_achievement_progress(
    achievement_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取特定成就的进度详情
    
    - 返回成就的当前进度、当前值、目标值等详细信息
    """
    try:
        service = AchievementService(db)
        progress_detail = service.get_achievement_progress_detail(current_user.id, achievement_id)
        return progress_detail
    except ValueError as e:
        logger.error(f"Achievement not found: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error fetching achievement progress for user {current_user.id}, achievement {achievement_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取成就进度失败"
        )


@router.get("/{achievement_id}", response_model=AchievementResponse)
async def get_achievement(
    achievement_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取成就详情
    """
    achievement = db.query(Achievement).filter(Achievement.id == achievement_id).first()
    
    if not achievement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="成就不存在"
        )
    
    return achievement


# ==================== 管理员接口 ====================

@router.post("", response_model=AchievementResponse, status_code=status.HTTP_201_CREATED)
@require_role(UserRole.ADMIN)
async def create_achievement(
    achievement_data: AchievementCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    创建成就（仅管理员）
    
    - 定义成就名称、描述、触发条件等
    """
    try:
        # 验证触发条件格式
        if 'event_type' not in achievement_data.trigger_condition:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="触发条件必须包含event_type字段"
            )
        
        achievement = Achievement(
            name=achievement_data.name,
            description=achievement_data.description,
            icon_url=achievement_data.icon_url,
            trigger_condition=achievement_data.trigger_condition,
            points=achievement_data.points
        )
        
        db.add(achievement)
        db.commit()
        db.refresh(achievement)
        
        logger.info(f"Achievement {achievement.name} created by admin {current_user.id}")
        return achievement
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating achievement: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="创建成就失败"
        )


@router.put("/{achievement_id}", response_model=AchievementResponse)
@require_role(UserRole.ADMIN)
async def update_achievement(
    achievement_id: UUID,
    achievement_data: AchievementUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    更新成就（仅管理员）
    """
    achievement = db.query(Achievement).filter(Achievement.id == achievement_id).first()
    
    if not achievement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="成就不存在"
        )
    
    try:
        # 更新字段
        update_data = achievement_data.model_dump(exclude_unset=True)
        
        # 验证触发条件格式
        if 'trigger_condition' in update_data:
            if 'event_type' not in update_data['trigger_condition']:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="触发条件必须包含event_type字段"
                )
        
        for field, value in update_data.items():
            setattr(achievement, field, value)
        
        db.commit()
        db.refresh(achievement)
        
        logger.info(f"Achievement {achievement.name} updated by admin {current_user.id}")
        return achievement
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating achievement {achievement_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新成就失败"
        )


@router.delete("/{achievement_id}", status_code=status.HTTP_204_NO_CONTENT)
@require_role(UserRole.ADMIN)
async def delete_achievement(
    achievement_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    删除成就（仅管理员）
    
    - 删除成就定义，但保留用户已解锁的记录
    """
    achievement = db.query(Achievement).filter(Achievement.id == achievement_id).first()
    
    if not achievement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="成就不存在"
        )
    
    try:
        # 注意：不删除UserAchievement记录，保留用户的解锁历史
        db.delete(achievement)
        db.commit()
        
        logger.info(f"Achievement {achievement.name} deleted by admin {current_user.id}")
        return None
    
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting achievement {achievement_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="删除成就失败"
        )


@router.get("/admin/all", response_model=List[AchievementResponse])
@require_role(UserRole.ADMIN)
async def get_all_achievements_admin(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取所有成就定义（仅管理员）
    
    - 返回系统中定义的所有成就
    """
    try:
        achievements = db.query(Achievement).all()
        return achievements
    except Exception as e:
        logger.error(f"Error fetching all achievements: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取成就列表失败"
        )


@router.post("/admin/retroactive-unlock")
@require_role(UserRole.ADMIN)
async def trigger_retroactive_unlock(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    触发追溯解锁（所有用户）（仅管理员）
    
    - 检查所有用户的成就完成情况
    - 为已满足条件但未解锁的成就进行补发
    """
    try:
        logger.info(f"Admin {current_user.id} triggered retroactive unlock for all users")
        
        service = RetroactiveUnlockService(db)
        result = await service.unlock_all_users()
        
        logger.info(f"Retroactive unlock completed: {result['total_unlocked']} achievements unlocked for {result['processed_users']} users")
        
        return {
            'success': True,
            'message': f"追溯解锁完成：为 {result['processed_users']} 个用户解锁了 {result['total_unlocked']} 个成就",
            'data': result
        }
    
    except Exception as e:
        logger.error(f"Error during retroactive unlock: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"追溯解锁失败: {str(e)}"
        )


@router.post("/admin/retroactive-unlock/{user_id}")
@require_role(UserRole.ADMIN)
async def trigger_user_retroactive_unlock(
    user_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    为特定用户触发追溯解锁（仅管理员）
    
    - 检查指定用户的成就完成情况
    - 为已满足条件但未解锁的成就进行补发
    """
    try:
        # 验证用户是否存在
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在"
            )
        
        logger.info(f"Admin {current_user.id} triggered retroactive unlock for user {user_id}")
        
        service = RetroactiveUnlockService(db)
        result = await service.unlock_for_user(user_id)
        
        logger.info(f"Retroactive unlock completed for user {user_id}: {result['unlocked_count']} achievements unlocked")
        
        return {
            'success': True,
            'message': f"为用户 {user.username} 解锁了 {result['unlocked_count']} 个成就",
            'data': result
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during retroactive unlock for user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"追溯解锁失败: {str(e)}"
        )


@router.post("/admin/unlock-achievement/{achievement_id}")
@require_role(UserRole.ADMIN)
async def unlock_achievement_for_all(
    achievement_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    为所有符合条件的用户解锁特定成就（仅管理员）
    
    - 用于新增成就后的批量解锁
    - 检查所有用户是否满足该成就的条件
    - 为符合条件的用户解锁该成就
    """
    try:
        # 验证成就是否存在
        achievement = db.query(Achievement).filter(Achievement.id == achievement_id).first()
        if not achievement:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="成就不存在"
            )
        
        logger.info(f"Admin {current_user.id} triggered unlock for achievement {achievement_id} ({achievement.name})")
        
        service = RetroactiveUnlockService(db)
        result = await service.unlock_specific_achievement(achievement_id)
        
        logger.info(f"Achievement unlock completed: {result['unlocked_count']} users unlocked achievement '{achievement.name}'")
        
        return {
            'success': True,
            'message': f"为 {result['unlocked_count']} 个用户解锁了成就「{achievement.name}」",
            'data': result
        }
    
    except HTTPException:
        raise
    except ValueError as e:
        logger.error(f"Achievement not found: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error during achievement unlock for achievement {achievement_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"成就解锁失败: {str(e)}"
        )


@router.get("/admin/health-check")
@require_role(UserRole.ADMIN)
async def achievement_system_health_check(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    成就系统健康检查（仅管理员）
    
    - 检查成就系统的运行状态
    - 返回系统统计信息和潜在问题
    """
    try:
        logger.info(f"Admin {current_user.id} requested achievement system health check")
        
        # 统计成就定义数量
        total_achievements = db.query(Achievement).count()
        
        # 统计用户数量
        total_users = db.query(User).count()
        
        # 统计已解锁成就记录数量
        total_unlocked = db.query(UserAchievement).filter(
            UserAchievement.progress == 100
        ).count()
        
        # 统计进行中的成就记录数量
        in_progress = db.query(UserAchievement).filter(
            and_(
                UserAchievement.progress > 0,
                UserAchievement.progress < 100
            )
        ).count()
        
        # 检查是否有无效的成就定义（缺少必要字段）
        invalid_achievements = []
        achievements = db.query(Achievement).all()
        for achievement in achievements:
            if not achievement.trigger_condition or 'event_type' not in achievement.trigger_condition:
                invalid_achievements.append({
                    'id': str(achievement.id),
                    'name': achievement.name,
                    'issue': '缺少有效的触发条件'
                })
        
        # 计算平均解锁率
        avg_unlock_rate = 0
        if total_users > 0 and total_achievements > 0:
            avg_unlock_rate = round((total_unlocked / (total_users * total_achievements)) * 100, 2)
        
        health_status = {
            'status': 'healthy' if len(invalid_achievements) == 0 else 'warning',
            'timestamp': datetime.utcnow().isoformat(),
            'statistics': {
                'total_achievements': total_achievements,
                'total_users': total_users,
                'total_unlocked': total_unlocked,
                'in_progress': in_progress,
                'average_unlock_rate': avg_unlock_rate
            },
            'issues': invalid_achievements,
            'message': '成就系统运行正常' if len(invalid_achievements) == 0 else f'发现 {len(invalid_achievements)} 个无效的成就定义'
        }
        
        logger.info(f"Health check completed: {health_status['status']}")
        
        return health_status
    
    except Exception as e:
        logger.error(f"Error during health check: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"健康检查失败: {str(e)}"
        )


@router.get("/admin/logs")
@require_role(UserRole.ADMIN)
async def get_achievement_logs(
    limit: int = Query(100, ge=1, le=1000, description="返回的日志条数"),
    level: Optional[str] = Query(None, description="日志级别过滤 (INFO, WARNING, ERROR)"),
    user_id: Optional[UUID] = Query(None, description="用户ID过滤"),
    hours: int = Query(24, ge=1, le=168, description="时间范围（小时）"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取成就系统日志（仅管理员）
    
    - 查询最近的成就系统日志
    - 支持按级别、用户、时间范围过滤
    """
    try:
        logger.info(
            f"Admin {current_user.id} requested achievement logs: "
            f"limit={limit}, level={level}, user_id={user_id}, hours={hours}"
        )
        
        from achievement_logging_service import AchievementLoggingService
        logging_service = AchievementLoggingService(db)
        
        logs = logging_service.get_recent_logs(
            limit=limit,
            level=level,
            user_id=user_id,
            hours=hours
        )
        
        return {
            'success': True,
            'count': len(logs),
            'logs': logs,
            'filters': {
                'limit': limit,
                'level': level,
                'user_id': str(user_id) if user_id else None,
                'hours': hours
            }
        }
    
    except Exception as e:
        logger.error(f"Error fetching achievement logs: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取日志失败: {str(e)}"
        )


@router.get("/admin/error-stats")
@require_role(UserRole.ADMIN)
async def get_achievement_error_statistics(
    hours: int = Query(24, ge=1, le=168, description="时间范围（小时）"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取成就系统错误统计（仅管理员）
    
    - 统计指定时间范围内的错误信息
    - 按错误类型分组统计
    """
    try:
        logger.info(f"Admin {current_user.id} requested error statistics for last {hours} hours")
        
        from achievement_logging_service import AchievementLoggingService
        logging_service = AchievementLoggingService(db)
        
        stats = logging_service.get_error_statistics(hours=hours)
        
        return {
            'success': True,
            'data': stats
        }
    
    except Exception as e:
        logger.error(f"Error fetching error statistics: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取错误统计失败: {str(e)}"
        )


@router.get("/admin/metrics")
@require_role(UserRole.ADMIN)
async def get_achievement_system_metrics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取成就系统指标（仅管理员）
    
    - 返回系统运行指标和统计信息
    - 包括解锁率、活跃度等
    """
    try:
        logger.info(f"Admin {current_user.id} requested system metrics")
        
        from achievement_logging_service import AchievementLoggingService
        logging_service = AchievementLoggingService(db)
        
        metrics = logging_service.get_system_metrics()
        
        return {
            'success': True,
            'data': metrics
        }
    
    except Exception as e:
        logger.error(f"Error fetching system metrics: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取系统指标失败: {str(e)}"
        )


@router.get("/admin/performance-metrics")
@require_role(UserRole.ADMIN)
async def get_achievement_performance_metrics(
    current_user: User = Depends(get_current_user)
):
    """
    获取成就系统性能指标（仅管理员）
    
    - 返回缓存命中率、平均检查时间等性能指标
    - 用于监控和优化系统性能
    """
    try:
        logger.info(f"Admin {current_user.id} requested performance metrics")
        
        from achievement_service import get_achievement_performance_metrics
        
        metrics = get_achievement_performance_metrics()
        
        return {
            'success': True,
            'data': metrics,
            'message': '性能指标获取成功'
        }
    
    except Exception as e:
        logger.error(f"Error fetching performance metrics: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取性能指标失败: {str(e)}"
        )


@router.post("/admin/reset-performance-metrics")
@require_role(UserRole.ADMIN)
async def reset_achievement_performance_metrics(
    current_user: User = Depends(get_current_user)
):
    """
    重置成就系统性能指标（仅管理员）
    
    - 清零所有性能计数器
    - 用于重新开始性能监控
    """
    try:
        logger.info(f"Admin {current_user.id} reset performance metrics")
        
        from achievement_service import reset_achievement_performance_metrics
        
        reset_achievement_performance_metrics()
        
        return {
            'success': True,
            'message': '性能指标已重置'
        }
    
    except Exception as e:
        logger.error(f"Error resetting performance metrics: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"重置性能指标失败: {str(e)}"
        )


@router.post("/admin/clear-cache")
@require_role(UserRole.ADMIN)
async def clear_achievement_cache(
    current_user: User = Depends(get_current_user)
):
    """
    清除成就系统缓存（仅管理员）
    
    - 清除所有成就相关的缓存数据
    - 用于强制刷新缓存或排查问题
    """
    try:
        logger.info(f"Admin {current_user.id} requested cache clear")
        
        from achievement_service import clear_achievement_cache
        from cache_service import cache_service
        
        # 清除内存缓存
        clear_achievement_cache()
        
        # 清除Redis缓存中的成就相关数据
        cleared_count = 0
        if cache_service:
            try:
                # 清除成就定义缓存
                cleared_count += cache_service.delete_pattern("achievement_definitions:*")
                # 清除用户成就缓存
                cleared_count += cache_service.delete_pattern("achievement:user:*")
                cleared_count += cache_service.delete_pattern("user_achievements:*")
            except Exception as e:
                logger.warning(f"Error clearing Redis cache: {e}")
        
        return {
            'success': True,
            'message': f'成就缓存已清除（清除了 {cleared_count} 个缓存键）'
        }
    
    except Exception as e:
        logger.error(f"Error clearing cache: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"清除缓存失败: {str(e)}"
        )
