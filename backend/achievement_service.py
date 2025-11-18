"""
成就系统服务
处理成就检查、解锁和进度跟踪
"""
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, func
from models import Achievement, UserAchievement, User, QuizRecord, TeachingMaterial, Exercise, Poetry, PoetryImage
from schemas_achievements import AchievementUnlockNotification, AchievementProgressUpdate
from websocket_manager import manager, safe_send_achievement_notification
from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime
from functools import lru_cache
import logging
import time

logger = logging.getLogger(__name__)

# 性能监控指标
achievement_metrics = {
    'check_count': 0,
    'unlock_count': 0,
    'progress_update_count': 0,
    'cache_hits': 0,
    'cache_misses': 0,
    'total_check_time': 0.0,
    'avg_check_time': 0.0,
    'batch_operations': 0
}

# 延迟导入日志服务以避免循环依赖
def get_achievement_logging_service(db: Session):
    """获取成就日志服务"""
    try:
        from achievement_logging_service import AchievementLoggingService
        return AchievementLoggingService(db)
    except Exception as e:
        logger.warning(f"Failed to import achievement logging service: {e}")
        return None


# 延迟导入缓存服务
def get_cache_service():
    """获取缓存服务"""
    try:
        from cache_service import cache_service
        return cache_service
    except Exception as e:
        logger.warning(f"Failed to import cache service: {e}")
        return None


@lru_cache(maxsize=128)
def get_cached_achievement_definitions(db_id: int) -> List[Achievement]:
    """
    缓存成就定义（使用LRU缓存）
    
    Args:
        db_id: 数据库会话ID（用于缓存键）
    
    Returns:
        成就定义列表
    
    注意：这是内存级缓存，适用于成就定义不经常变化的场景
    """
    # 注意：这里不能直接缓存db查询结果，因为Session对象不能跨线程
    # 实际使用时需要在调用处传入db并查询
    return []


def clear_achievement_cache():
    """清除成就定义缓存"""
    get_cached_achievement_definitions.cache_clear()
    logger.info("Achievement definition cache cleared")


class AchievementService:
    """成就服务类"""
    
    # 事件类型常量
    EVENT_QUIZ_COMPLETED = "quiz_completed"
    EVENT_QUIZ_CREATED = "quiz_created"
    EVENT_MATERIAL_GENERATED = "material_generated"
    EVENT_EXERCISE_GENERATED = "exercise_generated"
    EVENT_POETRY_ADDED = "poetry_added"
    EVENT_IMAGE_GENERATED = "image_generated"
    EVENT_HIGH_SCORE = "high_score"
    EVENT_PERFECT_SCORE = "perfect_score"
    EVENT_CONSECUTIVE_DAYS = "consecutive_days"
    
    def __init__(self, db: Session):
        self.db = db
        self.cache_service = get_cache_service()
    
    def _get_achievement_definitions_cached(self, event_type: str = None) -> List[Achievement]:
        """
        获取成就定义（带缓存）
        
        Args:
            event_type: 事件类型（可选，用于筛选）
        
        Returns:
            成就定义列表
        """
        cache_key = f"achievement_definitions:{event_type or 'all'}"
        
        # 尝试从Redis缓存获取
        if self.cache_service:
            try:
                cached_data = self.cache_service.get(cache_key)
                if cached_data:
                    achievement_metrics['cache_hits'] += 1
                    logger.debug(f"Achievement definitions cache hit for event: {event_type}")
                    # 从缓存的ID列表重新查询（保持Session一致性）
                    achievement_ids = cached_data.get('ids', [])
                    if achievement_ids:
                        return self.db.query(Achievement).filter(
                            Achievement.id.in_(achievement_ids)
                        ).all()
            except Exception as e:
                logger.warning(f"Error reading achievement cache: {e}")
        
        # 缓存未命中，从数据库查询
        achievement_metrics['cache_misses'] += 1
        logger.debug(f"Achievement definitions cache miss for event: {event_type}")
        
        query = self.db.query(Achievement)
        if event_type:
            # 使用 cast 来正确处理 JSON 字段
            from sqlalchemy import cast, String
            query = query.filter(
                cast(Achievement.trigger_condition['event_type'], String) == event_type
            )
        
        achievements = query.all()
        
        # 存入缓存（仅存储ID列表）
        if self.cache_service and achievements:
            try:
                cache_data = {
                    'ids': [str(a.id) for a in achievements],
                    'count': len(achievements)
                }
                # 成就定义缓存1小时
                self.cache_service.set(cache_key, cache_data, ttl=3600)
            except Exception as e:
                logger.warning(f"Error writing achievement cache: {e}")
        
        return achievements
    
    async def check_and_unlock_achievements(self, user_id: UUID, event_type: str, event_data: Dict[str, Any] = None):
        """
        检查并解锁成就（优化版本）
        
        Args:
            user_id: 用户ID
            event_type: 事件类型
            event_data: 事件数据（可选）
        """
        start_time = time.time()
        logging_service = get_achievement_logging_service(self.db)
        
        try:
            achievement_metrics['check_count'] += 1
            logger.info(f"Checking achievements for user {user_id}, event: {event_type}")
            
            # 使用缓存获取成就定义
            achievements = self._get_achievement_definitions_cached(event_type)
            
            logger.debug(f"Found {len(achievements)} achievements for event type: {event_type}")
            
            # 批量查询用户已有的成就记录（优化：一次查询所有）
            achievement_ids = [a.id for a in achievements]
            existing_achievements = {}
            if achievement_ids:
                user_achievements = self.db.query(UserAchievement).filter(
                    and_(
                        UserAchievement.user_id == user_id,
                        UserAchievement.achievement_id.in_(achievement_ids)
                    )
                ).all()
                existing_achievements = {ua.achievement_id: ua for ua in user_achievements}
            
            # 批量处理成就检查
            unlocked_achievements = []
            progress_updates = []
            
            for achievement in achievements:
                try:
                    # 使用预加载的数据检查是否已解锁
                    existing = existing_achievements.get(achievement.id)
                    
                    if existing and existing.progress == 100:
                        logger.debug(f"Achievement {achievement.name} already unlocked for user {user_id}")
                        continue  # 已解锁，跳过
                    
                    # 检查触发条件
                    condition = achievement.trigger_condition
                    is_unlocked, progress = await self._check_condition(user_id, condition, event_data)
                    
                    if is_unlocked:
                        # 收集需要解锁的成就（批量处理）
                        logger.info(f"Achievement {achievement.name} ready to unlock for user {user_id}")
                        unlocked_achievements.append((achievement, existing))
                    elif progress > 0:
                        # 收集需要更新进度的成就（批量处理）
                        old_progress = existing.progress if existing else 0
                        if progress > old_progress:
                            logger.debug(f"Achievement {achievement.name} progress: {old_progress}% -> {progress}%")
                            progress_updates.append((achievement, existing, progress, event_data))
                
                except Exception as e:
                    # 单个成就检查失败不影响其他成就
                    logger.error(
                        f"Error checking achievement {achievement.id} ({achievement.name}) for user {user_id}: {e}",
                        exc_info=True
                    )
                    if logging_service:
                        logging_service.log_error(
                            operation="check_achievement",
                            error_message=str(e),
                            user_id=user_id,
                            achievement_id=achievement.id,
                            details={'event_type': event_type}
                        )
                    continue
            
            # 批量解锁成就
            if unlocked_achievements:
                achievement_metrics['batch_operations'] += 1
                await self._batch_unlock_achievements(user_id, unlocked_achievements)
            
            # 批量更新进度
            if progress_updates:
                achievement_metrics['batch_operations'] += 1
                await self._batch_update_progress(user_id, progress_updates)
            
            # 使用户成就缓存失效
            if self.cache_service and (unlocked_achievements or progress_updates):
                try:
                    self.cache_service.invalidate_user_achievements(str(user_id))
                except Exception as e:
                    logger.warning(f"Error invalidating user achievements cache: {e}")
            
            # 记录性能指标
            elapsed_time = time.time() - start_time
            achievement_metrics['total_check_time'] += elapsed_time
            achievement_metrics['avg_check_time'] = (
                achievement_metrics['total_check_time'] / achievement_metrics['check_count']
            )
            logger.debug(f"Achievement check completed in {elapsed_time:.3f}s")
            
            # 记录成功日志
            if logging_service:
                logging_service.log_achievement_check(
                    user_id=user_id,
                    event_type=event_type,
                    success=True,
                    details={
                        'achievements_checked': len(achievements),
                        'unlocked': len(unlocked_achievements),
                        'progress_updated': len(progress_updates),
                        'elapsed_time': elapsed_time
                    }
                )
        
        except Exception as e:
            logger.error(
                f"Error checking achievements for user {user_id}, event: {event_type}. Error: {e}",
                exc_info=True
            )
            if logging_service:
                logging_service.log_achievement_check(
                    user_id=user_id,
                    event_type=event_type,
                    success=False,
                    details={'error': str(e)}
                )
    
    async def _check_condition(self, user_id: UUID, condition: Dict[str, Any], event_data: Dict[str, Any] = None) -> tuple[bool, int]:
        """
        检查成就触发条件
        
        Returns:
            (是否解锁, 进度百分比)
        """
        event_type = condition.get('event_type')
        threshold = condition.get('threshold')
        target_value = condition.get('target_value')
        
        # 根据事件类型检查条件
        if event_type == self.EVENT_QUIZ_COMPLETED:
            count = self.db.query(func.count(QuizRecord.id)).filter(
                QuizRecord.user_id == user_id
            ).scalar()
            
            if threshold:
                progress = min(int((count / threshold) * 100), 100)
                return count >= threshold, progress
            return True, 100
        
        elif event_type == self.EVENT_QUIZ_CREATED:
            # 查询用户创建的测验数量
            from models import Quiz
            count = self.db.query(func.count(Quiz.id)).filter(
                Quiz.user_id == user_id
            ).scalar()
            
            if threshold:
                progress = min(int((count / threshold) * 100), 100)
                return count >= threshold, progress
            return True, 100
        
        elif event_type == self.EVENT_MATERIAL_GENERATED:
            count = self.db.query(func.count(TeachingMaterial.id)).filter(
                TeachingMaterial.user_id == user_id
            ).scalar()
            
            if threshold:
                progress = min(int((count / threshold) * 100), 100)
                return count >= threshold, progress
            return True, 100
        
        elif event_type == self.EVENT_EXERCISE_GENERATED:
            count = self.db.query(func.count(Exercise.id)).filter(
                Exercise.user_id == user_id
            ).scalar()
            
            if threshold:
                progress = min(int((count / threshold) * 100), 100)
                return count >= threshold, progress
            return True, 100
        
        elif event_type == self.EVENT_POETRY_ADDED:
            count = self.db.query(func.count(Poetry.id)).filter(
                Poetry.user_id == user_id
            ).scalar()
            
            if threshold:
                progress = min(int((count / threshold) * 100), 100)
                return count >= threshold, progress
            return True, 100
        
        elif event_type == self.EVENT_IMAGE_GENERATED:
            count = self.db.query(func.count(PoetryImage.id)).filter(
                PoetryImage.user_id == user_id
            ).scalar()
            
            if threshold:
                progress = min(int((count / threshold) * 100), 100)
                return count >= threshold, progress
            return True, 100
        
        elif event_type == self.EVENT_HIGH_SCORE:
            # 检查是否有高分记录
            if event_data and 'score' in event_data:
                score = event_data['score']
                if target_value and score >= target_value:
                    return True, 100
            
            # 检查历史最高分
            max_score = self.db.query(func.max(QuizRecord.score)).filter(
                QuizRecord.user_id == user_id
            ).scalar()
            
            if max_score and target_value:
                progress = min(int((max_score / target_value) * 100), 100)
                return max_score >= target_value, progress
            return False, 0
        
        elif event_type == self.EVENT_PERFECT_SCORE:
            # 检查是否有满分记录
            perfect_count = self.db.query(func.count(QuizRecord.id)).filter(
                and_(
                    QuizRecord.user_id == user_id,
                    QuizRecord.score >= 100
                )
            ).scalar()
            
            if threshold:
                progress = min(int((perfect_count / threshold) * 100), 100)
                return perfect_count >= threshold, progress
            return perfect_count > 0, 100 if perfect_count > 0 else 0
        
        return False, 0
    
    async def _batch_unlock_achievements(
        self, 
        user_id: UUID, 
        achievements_to_unlock: List[tuple]
    ):
        """
        批量解锁成就（性能优化）
        
        Args:
            user_id: 用户ID
            achievements_to_unlock: [(achievement, existing_record), ...]
        """
        logging_service = get_achievement_logging_service(self.db)
        
        try:
            logger.info(f"Batch unlocking {len(achievements_to_unlock)} achievements for user {user_id}")
            
            now = datetime.utcnow()
            new_records = []
            
            for achievement, existing in achievements_to_unlock:
                if existing:
                    # 更新现有记录
                    existing.progress = 100
                    existing.unlocked_at = now
                else:
                    # 创建新记录
                    new_record = UserAchievement(
                        user_id=user_id,
                        achievement_id=achievement.id,
                        progress=100,
                        unlocked_at=now
                    )
                    new_records.append(new_record)
            
            # 批量插入新记录
            if new_records:
                self.db.bulk_save_objects(new_records)
            
            # 提交事务
            self.db.commit()
            achievement_metrics['unlock_count'] += len(achievements_to_unlock)
            
            logger.info(f"Successfully unlocked {len(achievements_to_unlock)} achievements in batch")
            
            # 发送WebSocket通知（异步，不阻塞）
            for achievement, _ in achievements_to_unlock:
                try:
                    notification = AchievementUnlockNotification(
                        achievement_id=achievement.id,
                        achievement_name=achievement.name,
                        achievement_description=achievement.description,
                        achievement_icon_url=achievement.icon_url,
                        points=achievement.points,
                        unlocked_at=now
                    )
                    
                    await safe_send_achievement_notification(
                        str(user_id),
                        notification.model_dump(mode='json')
                    )
                except Exception as e:
                    logger.warning(f"Failed to send notification for {achievement.name}: {e}")
            
            # 记录日志
            if logging_service:
                for achievement, _ in achievements_to_unlock:
                    logging_service.log_achievement_unlock(
                        user_id=user_id,
                        achievement_id=achievement.id,
                        achievement_name=achievement.name,
                        success=True,
                        notification_sent=True,
                        details={'batch_operation': True, 'points': achievement.points}
                    )
        
        except Exception as e:
            logger.error(f"Error in batch unlock for user {user_id}: {e}", exc_info=True)
            self.db.rollback()
            
            if logging_service:
                logging_service.log_error(
                    operation="batch_unlock",
                    error_message=str(e),
                    user_id=user_id,
                    details={'count': len(achievements_to_unlock)}
                )
    
    async def _batch_update_progress(
        self,
        user_id: UUID,
        progress_updates: List[tuple]
    ):
        """
        批量更新成就进度（性能优化）
        
        Args:
            user_id: 用户ID
            progress_updates: [(achievement, existing_record, progress, event_data), ...]
        """
        logging_service = get_achievement_logging_service(self.db)
        
        try:
            logger.info(f"Batch updating progress for {len(progress_updates)} achievements, user {user_id}")
            
            new_records = []
            
            for achievement, existing, progress, event_data in progress_updates:
                if existing:
                    # 更新现有记录
                    existing.progress = progress
                else:
                    # 创建新记录
                    new_record = UserAchievement(
                        user_id=user_id,
                        achievement_id=achievement.id,
                        progress=progress
                    )
                    new_records.append(new_record)
            
            # 批量插入新记录
            if new_records:
                self.db.bulk_save_objects(new_records)
            
            # 提交事务
            self.db.commit()
            achievement_metrics['progress_update_count'] += len(progress_updates)
            
            logger.info(f"Successfully updated progress for {len(progress_updates)} achievements in batch")
            
            # 发送进度更新通知（可选，避免过多通知）
            # 只为进度显著变化的成就发送通知
            for achievement, existing, progress, event_data in progress_updates:
                old_progress = existing.progress if existing else 0
                # 只在进度增加超过10%时发送通知
                if progress - old_progress >= 10:
                    try:
                        condition = achievement.trigger_condition
                        threshold = condition.get('threshold', 0)
                        current_value = int((progress / 100) * threshold) if threshold else 0
                        
                        progress_update = AchievementProgressUpdate(
                            achievement_id=achievement.id,
                            achievement_name=achievement.name,
                            progress=progress,
                            current_value=current_value,
                            target_value=threshold
                        )
                        
                        await safe_send_achievement_notification(
                            str(user_id),
                            progress_update.model_dump(mode='json')
                        )
                    except Exception as e:
                        logger.debug(f"Failed to send progress notification for {achievement.name}: {e}")
            
            # 记录日志
            if logging_service:
                for achievement, existing, progress, event_data in progress_updates:
                    old_progress = existing.progress if existing else 0
                    logging_service.log_progress_update(
                        user_id=user_id,
                        achievement_id=achievement.id,
                        achievement_name=achievement.name,
                        old_progress=old_progress,
                        new_progress=progress,
                        success=True,
                        details={'batch_operation': True}
                    )
        
        except Exception as e:
            logger.error(f"Error in batch progress update for user {user_id}: {e}", exc_info=True)
            self.db.rollback()
            
            if logging_service:
                logging_service.log_error(
                    operation="batch_progress_update",
                    error_message=str(e),
                    user_id=user_id,
                    details={'count': len(progress_updates)}
                )
    
    async def _unlock_achievement(self, user_id: UUID, achievement: Achievement):
        """解锁成就（单个，保留用于向后兼容）"""
        logging_service = get_achievement_logging_service(self.db)
        notification_sent = False
        
        try:
            achievement_metrics['unlock_count'] += 1
            logger.info(f"Unlocking achievement {achievement.name} (ID: {achievement.id}) for user {user_id}")
            
            # 创建或更新用户成就记录
            user_achievement = self.db.query(UserAchievement).filter(
                and_(
                    UserAchievement.user_id == user_id,
                    UserAchievement.achievement_id == achievement.id
                )
            ).first()
            
            if user_achievement:
                user_achievement.progress = 100
                user_achievement.unlocked_at = datetime.utcnow()
            else:
                user_achievement = UserAchievement(
                    user_id=user_id,
                    achievement_id=achievement.id,
                    progress=100,
                    unlocked_at=datetime.utcnow()
                )
                self.db.add(user_achievement)
            
            self.db.commit()
            logger.info(f"Achievement {achievement.name} successfully unlocked in database for user {user_id}")
            
            # 通过WebSocket推送解锁通知（带错误处理）
            try:
                notification = AchievementUnlockNotification(
                    achievement_id=achievement.id,
                    achievement_name=achievement.name,
                    achievement_description=achievement.description,
                    achievement_icon_url=achievement.icon_url,
                    points=achievement.points,
                    unlocked_at=user_achievement.unlocked_at
                )
                
                notification_sent = await safe_send_achievement_notification(
                    str(user_id),
                    notification.model_dump(mode='json')
                )
                
                if notification_sent:
                    logger.info(f"Achievement unlock notification sent successfully for {achievement.name}, user {user_id}")
                else:
                    logger.warning(
                        f"Achievement {achievement.name} unlocked for user {user_id}, "
                        f"but notification failed. User will see it on next refresh."
                    )
            except Exception as e:
                logger.error(
                    f"Error sending achievement unlock notification for {achievement.name}, user {user_id}: {e}",
                    exc_info=True
                )
                # 不抛出异常，因为成就已经解锁，只是通知失败
            
            # 记录解锁日志
            if logging_service:
                logging_service.log_achievement_unlock(
                    user_id=user_id,
                    achievement_id=achievement.id,
                    achievement_name=achievement.name,
                    success=True,
                    notification_sent=notification_sent,
                    details={'points': achievement.points}
                )
        
        except Exception as e:
            logger.error(
                f"Error unlocking achievement {achievement.id} ({achievement.name}) for user {user_id}: {e}",
                exc_info=True
            )
            self.db.rollback()
            
            # 记录失败日志
            if logging_service:
                logging_service.log_achievement_unlock(
                    user_id=user_id,
                    achievement_id=achievement.id,
                    achievement_name=achievement.name,
                    success=False,
                    notification_sent=False,
                    details={'error': str(e)}
                )
    
    async def _update_progress(self, user_id: UUID, achievement: Achievement, progress: int, event_data: Dict[str, Any] = None):
        """更新成就进度（单个，保留用于向后兼容）"""
        logging_service = get_achievement_logging_service(self.db)
        old_progress = 0
        
        try:
            achievement_metrics['progress_update_count'] += 1
            logger.debug(f"Updating progress for achievement {achievement.name}, user {user_id}: {progress}%")
            
            # 查找或创建用户成就记录
            user_achievement = self.db.query(UserAchievement).filter(
                and_(
                    UserAchievement.user_id == user_id,
                    UserAchievement.achievement_id == achievement.id
                )
            ).first()
            
            if user_achievement:
                old_progress = user_achievement.progress
                
                # 只在进度增加时更新
                if progress > user_achievement.progress:
                    user_achievement.progress = progress
                    self.db.commit()
                    
                    logger.info(
                        f"Progress updated for achievement {achievement.name}, user {user_id}: "
                        f"{old_progress}% -> {progress}%"
                    )
                    
                    # 推送进度更新通知（带错误处理）
                    try:
                        condition = achievement.trigger_condition
                        threshold = condition.get('threshold', 0)
                        current_value = int((progress / 100) * threshold) if threshold else 0
                        
                        progress_update = AchievementProgressUpdate(
                            achievement_id=achievement.id,
                            achievement_name=achievement.name,
                            progress=progress,
                            current_value=current_value,
                            target_value=threshold
                        )
                        
                        notification_sent = await safe_send_achievement_notification(
                            str(user_id),
                            progress_update.model_dump(mode='json')
                        )
                        
                        if not notification_sent:
                            logger.debug(
                                f"Progress update notification failed for achievement {achievement.name}, "
                                f"user {user_id}. Progress saved to database."
                            )
                    except Exception as e:
                        logger.error(
                            f"Error sending progress update notification for {achievement.name}, user {user_id}: {e}",
                            exc_info=True
                        )
                        # 不抛出异常，因为进度已经保存
                    
                    # 记录进度更新日志
                    if logging_service:
                        logging_service.log_progress_update(
                            user_id=user_id,
                            achievement_id=achievement.id,
                            achievement_name=achievement.name,
                            old_progress=old_progress,
                            new_progress=progress,
                            success=True
                        )
                else:
                    logger.debug(
                        f"Progress not updated for achievement {achievement.name}, user {user_id}: "
                        f"new progress {progress}% <= old progress {user_achievement.progress}%"
                    )
            else:
                # 创建新的进度记录
                user_achievement = UserAchievement(
                    user_id=user_id,
                    achievement_id=achievement.id,
                    progress=progress
                )
                self.db.add(user_achievement)
                self.db.commit()
                
                logger.info(f"New progress record created for achievement {achievement.name}, user {user_id}: {progress}%")
                
                # 记录进度更新日志
                if logging_service:
                    logging_service.log_progress_update(
                        user_id=user_id,
                        achievement_id=achievement.id,
                        achievement_name=achievement.name,
                        old_progress=0,
                        new_progress=progress,
                        success=True
                    )
        
        except Exception as e:
            logger.error(
                f"Error updating progress for achievement {achievement.id} ({achievement.name}), user {user_id}: {e}",
                exc_info=True
            )
            self.db.rollback()
            
            # 记录失败日志
            if logging_service:
                logging_service.log_progress_update(
                    user_id=user_id,
                    achievement_id=achievement.id,
                    achievement_name=achievement.name,
                    old_progress=old_progress,
                    new_progress=progress,
                    success=False,
                    details={'error': str(e)}
                )
    
    def get_user_achievements(self, user_id: UUID, include_locked: bool = True) -> List[Dict[str, Any]]:
        """
        获取用户的成就列表（优化版本，带缓存）
        
        Args:
            user_id: 用户ID
            include_locked: 是否包含未解锁的成就
        
        Returns:
            成就列表
        """
        # 尝试从缓存获取
        cache_key = f"user_achievements:{user_id}:{include_locked}"
        if self.cache_service:
            try:
                cached_data = self.cache_service.get(cache_key)
                if cached_data:
                    logger.debug(f"User achievements cache hit for user {user_id}")
                    return cached_data
            except Exception as e:
                logger.warning(f"Error reading user achievements cache: {e}")
        
        # 缓存未命中，从数据库查询
        # 优化：使用单次连接查询
        achievements = self.db.query(Achievement).all()
        
        # 优化：使用joinedload预加载关联数据
        user_achievements = self.db.query(UserAchievement).filter(
            UserAchievement.user_id == user_id
        ).all()
        
        # 创建用户成就映射
        user_achievement_map = {
            ua.achievement_id: ua for ua in user_achievements
        }
        
        result = []
        for achievement in achievements:
            user_achievement = user_achievement_map.get(achievement.id)
            
            achievement_data = {
                'id': achievement.id,
                'name': achievement.name,
                'description': achievement.description,
                'icon_url': achievement.icon_url,
                'points': achievement.points,
                'trigger_condition': achievement.trigger_condition,  # 添加触发条件用于前端分类
                'is_unlocked': user_achievement is not None and user_achievement.progress == 100,
                'unlocked_at': user_achievement.unlocked_at if user_achievement and user_achievement.progress == 100 else None,
                'progress': user_achievement.progress if user_achievement else 0
            }
            
            # 如果不包含未解锁的成就，只添加已解锁的
            if include_locked or achievement_data['is_unlocked']:
                result.append(achievement_data)
        
        # 存入缓存
        if self.cache_service:
            try:
                # 用户成就列表缓存10分钟
                self.cache_service.set(cache_key, result, ttl=600)
            except Exception as e:
                logger.warning(f"Error writing user achievements cache: {e}")
        
        return result
    
    def get_achievement_stats(self, user_id: UUID) -> Dict[str, Any]:
        """
        获取用户成就统计
        
        Returns:
            统计数据
        """
        total_achievements = self.db.query(func.count(Achievement.id)).scalar()
        
        unlocked_count = self.db.query(func.count(UserAchievement.id)).filter(
            and_(
                UserAchievement.user_id == user_id,
                UserAchievement.progress == 100
            )
        ).scalar()
        
        total_points = self.db.query(func.sum(Achievement.points)).join(
            UserAchievement,
            and_(
                UserAchievement.achievement_id == Achievement.id,
                UserAchievement.user_id == user_id,
                UserAchievement.progress == 100
            )
        ).scalar() or 0
        
        return {
            'total_achievements': total_achievements,
            'unlocked_count': unlocked_count,
            'locked_count': total_achievements - unlocked_count,
            'total_points': total_points,
            'completion_rate': round((unlocked_count / total_achievements * 100), 2) if total_achievements > 0 else 0
        }
    
    def get_achievement_progress_detail(self, user_id: UUID, achievement_id: UUID) -> Dict[str, Any]:
        """
        获取成就进度详情
        
        Args:
            user_id: 用户ID
            achievement_id: 成就ID
        
        Returns:
            {
                'achievement_id': UUID,
                'achievement_name': str,
                'achievement_description': str,
                'achievement_icon_url': str,
                'points': int,
                'progress': int,  # 0-100
                'current_value': int,
                'target_value': int,
                'is_unlocked': bool,
                'unlocked_at': datetime
            }
        """
        # 获取成就定义
        achievement = self.db.query(Achievement).filter(
            Achievement.id == achievement_id
        ).first()
        
        if not achievement:
            raise ValueError(f"Achievement {achievement_id} not found")
        
        # 获取用户成就记录
        user_achievement = self.db.query(UserAchievement).filter(
            and_(
                UserAchievement.user_id == user_id,
                UserAchievement.achievement_id == achievement_id
            )
        ).first()
        
        # 计算当前值和目标值
        condition = achievement.trigger_condition
        threshold = condition.get('threshold', 0)
        target_value = condition.get('target_value', threshold)
        
        progress = user_achievement.progress if user_achievement else 0
        current_value = int((progress / 100) * target_value) if target_value else 0
        
        return {
            'achievement_id': achievement.id,
            'achievement_name': achievement.name,
            'achievement_description': achievement.description,
            'achievement_icon_url': achievement.icon_url,
            'points': achievement.points,
            'progress': progress,
            'current_value': current_value,
            'target_value': target_value,
            'is_unlocked': user_achievement is not None and user_achievement.progress == 100,
            'unlocked_at': user_achievement.unlocked_at if user_achievement and user_achievement.progress == 100 else None
        }
    
    def get_achievements_by_category(self, user_id: UUID) -> Dict[str, List[Dict[str, Any]]]:
        """
        按类别获取成就
        
        Args:
            user_id: 用户ID
        
        Returns:
            {
                'learning': [...],  # 学习类成就
                'teaching': [...],  # 教学类成就
                'poetry': [...],    # 诗词类成就
                'other': [...]      # 其他类成就
            }
        """
        # 定义成就类别映射
        CATEGORY_MAPPING = {
            'learning': [
                self.EVENT_QUIZ_COMPLETED,
                self.EVENT_HIGH_SCORE,
                self.EVENT_PERFECT_SCORE,
                self.EVENT_CONSECUTIVE_DAYS
            ],
            'teaching': [
                self.EVENT_MATERIAL_GENERATED,
                self.EVENT_EXERCISE_GENERATED,
                self.EVENT_QUIZ_CREATED
            ],
            'poetry': [
                self.EVENT_POETRY_ADDED,
                self.EVENT_IMAGE_GENERATED
            ]
        }
        
        # 获取所有成就
        achievements = self.db.query(Achievement).all()
        
        # 获取用户成就记录
        user_achievements = self.db.query(UserAchievement).filter(
            UserAchievement.user_id == user_id
        ).all()
        
        # 创建用户成就映射
        user_achievement_map = {
            ua.achievement_id: ua for ua in user_achievements
        }
        
        # 按类别分组
        categorized = {
            'learning': [],
            'teaching': [],
            'poetry': [],
            'other': []
        }
        
        for achievement in achievements:
            user_achievement = user_achievement_map.get(achievement.id)
            
            achievement_data = {
                'id': achievement.id,
                'name': achievement.name,
                'description': achievement.description,
                'icon_url': achievement.icon_url,
                'points': achievement.points,
                'trigger_condition': achievement.trigger_condition,  # 添加触发条件用于前端分类
                'is_unlocked': user_achievement is not None and user_achievement.progress == 100,
                'unlocked_at': user_achievement.unlocked_at if user_achievement and user_achievement.progress == 100 else None,
                'progress': user_achievement.progress if user_achievement else 0
            }
            
            # 确定类别
            event_type = achievement.trigger_condition.get('event_type')
            category = 'other'
            
            for cat, events in CATEGORY_MAPPING.items():
                if event_type in events:
                    category = cat
                    break
            
            categorized[category].append(achievement_data)
        
        return categorized
    
    async def check_single_achievement(self, user_id: UUID, achievement_id: UUID) -> bool:
        """
        检查单个成就是否应该解锁
        用于追溯解锁
        
        Args:
            user_id: 用户ID
            achievement_id: 成就ID
        
        Returns:
            True if unlocked, False otherwise
        """
        try:
            # 获取成就定义
            achievement = self.db.query(Achievement).filter(
                Achievement.id == achievement_id
            ).first()
            
            if not achievement:
                logger.warning(f"Achievement {achievement_id} not found")
                return False
            
            # 检查是否已解锁
            existing = self.db.query(UserAchievement).filter(
                and_(
                    UserAchievement.user_id == user_id,
                    UserAchievement.achievement_id == achievement_id,
                    UserAchievement.progress == 100
                )
            ).first()
            
            if existing:
                return False  # 已解锁，无需再次解锁
            
            # 检查触发条件
            condition = achievement.trigger_condition
            is_unlocked, progress = await self._check_condition(user_id, condition)
            
            if is_unlocked:
                # 解锁成就
                await self._unlock_achievement(user_id, achievement)
                return True
            elif progress > 0:
                # 更新进度
                await self._update_progress(user_id, achievement, progress)
            
            return False
        
        except Exception as e:
            logger.error(f"Error checking single achievement {achievement_id} for user {user_id}: {e}")
            return False
    
    def get_category_stats(self, user_id: UUID) -> Dict[str, Any]:
        """
        获取各类别成就统计
        
        Args:
            user_id: 用户ID
        
        Returns:
            {
                'learning': {
                    'total': int,
                    'unlocked': int,
                    'in_progress': int,
                    'completion_rate': float,
                    'total_points': int,
                    'earned_points': int
                },
                'teaching': {...},
                'poetry': {...},
                'other': {...}
            }
        """
        # 定义成就类别映射
        CATEGORY_MAPPING = {
            'learning': [
                self.EVENT_QUIZ_COMPLETED,
                self.EVENT_HIGH_SCORE,
                self.EVENT_PERFECT_SCORE,
                self.EVENT_CONSECUTIVE_DAYS
            ],
            'teaching': [
                self.EVENT_MATERIAL_GENERATED,
                self.EVENT_EXERCISE_GENERATED,
                self.EVENT_QUIZ_CREATED
            ],
            'poetry': [
                self.EVENT_POETRY_ADDED,
                self.EVENT_IMAGE_GENERATED
            ]
        }
        
        # 获取所有成就
        achievements = self.db.query(Achievement).all()
        
        # 获取用户成就记录
        user_achievements = self.db.query(UserAchievement).filter(
            UserAchievement.user_id == user_id
        ).all()
        
        # 创建用户成就映射
        user_achievement_map = {
            ua.achievement_id: ua for ua in user_achievements
        }
        
        # 初始化统计数据
        category_stats = {
            'learning': {
                'total': 0,
                'unlocked': 0,
                'in_progress': 0,
                'completion_rate': 0.0,
                'total_points': 0,
                'earned_points': 0
            },
            'teaching': {
                'total': 0,
                'unlocked': 0,
                'in_progress': 0,
                'completion_rate': 0.0,
                'total_points': 0,
                'earned_points': 0
            },
            'poetry': {
                'total': 0,
                'unlocked': 0,
                'in_progress': 0,
                'completion_rate': 0.0,
                'total_points': 0,
                'earned_points': 0
            },
            'other': {
                'total': 0,
                'unlocked': 0,
                'in_progress': 0,
                'completion_rate': 0.0,
                'total_points': 0,
                'earned_points': 0
            }
        }
        
        # 统计各类别成就
        for achievement in achievements:
            # 确定类别
            event_type = achievement.trigger_condition.get('event_type')
            category = 'other'
            
            for cat, events in CATEGORY_MAPPING.items():
                if event_type in events:
                    category = cat
                    break
            
            # 更新总数和总积分
            category_stats[category]['total'] += 1
            category_stats[category]['total_points'] += achievement.points
            
            # 检查用户是否解锁或进行中
            user_achievement = user_achievement_map.get(achievement.id)
            
            if user_achievement:
                if user_achievement.progress == 100:
                    # 已解锁
                    category_stats[category]['unlocked'] += 1
                    category_stats[category]['earned_points'] += achievement.points
                elif user_achievement.progress > 0:
                    # 进行中
                    category_stats[category]['in_progress'] += 1
        
        # 计算完成率
        for category in category_stats:
            total = category_stats[category]['total']
            unlocked = category_stats[category]['unlocked']
            
            if total > 0:
                category_stats[category]['completion_rate'] = round((unlocked / total) * 100, 2)
            else:
                category_stats[category]['completion_rate'] = 0.0
        
        return category_stats


def get_achievement_performance_metrics() -> Dict[str, Any]:
    """
    获取成就系统性能指标
    
    Returns:
        性能指标字典
    """
    return {
        'check_count': achievement_metrics['check_count'],
        'unlock_count': achievement_metrics['unlock_count'],
        'progress_update_count': achievement_metrics['progress_update_count'],
        'cache_hits': achievement_metrics['cache_hits'],
        'cache_misses': achievement_metrics['cache_misses'],
        'cache_hit_rate': round(
            (achievement_metrics['cache_hits'] / 
             (achievement_metrics['cache_hits'] + achievement_metrics['cache_misses']) * 100)
            if (achievement_metrics['cache_hits'] + achievement_metrics['cache_misses']) > 0 else 0,
            2
        ),
        'total_check_time': round(achievement_metrics['total_check_time'], 3),
        'avg_check_time': round(achievement_metrics['avg_check_time'], 3),
        'batch_operations': achievement_metrics['batch_operations']
    }


def reset_achievement_performance_metrics():
    """重置性能指标"""
    global achievement_metrics
    achievement_metrics = {
        'check_count': 0,
        'unlock_count': 0,
        'progress_update_count': 0,
        'cache_hits': 0,
        'cache_misses': 0,
        'total_check_time': 0.0,
        'avg_check_time': 0.0,
        'batch_operations': 0
    }
    logger.info("Achievement performance metrics reset")


# 辅助函数：在其他模块中触发成就检查
async def trigger_achievement_check(db: Session, user_id: UUID, event_type: str, event_data: Dict[str, Any] = None):
    """
    触发成就检查的辅助函数
    带完整的错误处理，确保不影响主业务流程
    
    Args:
        db: 数据库会话
        user_id: 用户ID
        event_type: 事件类型
        event_data: 事件数据
    """
    try:
        logger.info(f"Triggering achievement check for user {user_id}, event: {event_type}")
        service = AchievementService(db)
        await service.check_and_unlock_achievements(user_id, event_type, event_data)
        logger.debug(f"Achievement check completed successfully for user {user_id}, event: {event_type}")
    except Exception as e:
        # 记录错误但不抛出异常，确保不影响主业务流程
        logger.error(
            f"Achievement check failed for user {user_id}, event: {event_type}. "
            f"Error: {str(e)}. Main business flow continues.",
            exc_info=True
        )
        # 不重新抛出异常


# 后台任务版本：使用FastAPI BackgroundTasks
async def trigger_achievement_check_background(db: Session, user_id: UUID, event_type: str, event_data: Dict[str, Any] = None):
    """
    后台任务版本的成就检查
    适用于FastAPI BackgroundTasks
    
    Args:
        db: 数据库会话
        user_id: 用户ID
        event_type: 事件类型
        event_data: 事件数据
    """
    await trigger_achievement_check(db, user_id, event_type, event_data)
