"""
追溯解锁服务
用于为已满足条件但未解锁的成就进行补发
"""
from sqlalchemy.orm import Session
from sqlalchemy import and_
from models import Achievement, UserAchievement, User
from achievement_service import AchievementService
from typing import Dict, Any, List
from uuid import UUID
import logging

logger = logging.getLogger(__name__)


class RetroactiveUnlockService:
    """追溯解锁服务类"""
    
    def __init__(self, db: Session):
        self.db = db
        self.achievement_service = AchievementService(db)
    
    async def unlock_for_user(self, user_id: UUID) -> Dict[str, Any]:
        """
        为单个用户追溯解锁成就
        
        Args:
            user_id: 用户ID
        
        Returns:
            {
                'user_id': UUID,
                'checked_count': int,
                'unlocked_count': int,
                'unlocked_achievements': List[str],
                'errors': List[str]
            }
        """
        logger.info(f"Starting retroactive unlock for user {user_id}")
        
        try:
            # 获取所有成就定义
            achievements = self.db.query(Achievement).all()
            logger.info(f"Found {len(achievements)} achievements to check for user {user_id}")
            
            checked_count = 0
            unlocked_count = 0
            unlocked_achievements = []
            errors = []
            
            for achievement in achievements:
                try:
                    checked_count += 1
                    
                    # 检查该成就是否应该解锁
                    was_unlocked = await self.achievement_service.check_single_achievement(
                        user_id, 
                        achievement.id
                    )
                    
                    if was_unlocked:
                        unlocked_count += 1
                        unlocked_achievements.append(achievement.name)
                        logger.info(f"Retroactively unlocked achievement '{achievement.name}' for user {user_id}")
                
                except Exception as e:
                    error_msg = f"Error checking achievement {achievement.name}: {str(e)}"
                    logger.error(f"Error during retroactive unlock for achievement {achievement.id}, user {user_id}: {e}", exc_info=True)
                    errors.append(error_msg)
                    # 继续处理其他成就
                    continue
            
            result = {
                'user_id': str(user_id),
                'checked_count': checked_count,
                'unlocked_count': unlocked_count,
                'unlocked_achievements': unlocked_achievements,
                'errors': errors
            }
            
            logger.info(
                f"Retroactive unlock completed for user {user_id}: "
                f"{unlocked_count}/{checked_count} achievements unlocked, {len(errors)} errors"
            )
            
            return result
        
        except Exception as e:
            logger.error(f"Critical error during retroactive unlock for user {user_id}: {e}", exc_info=True)
            raise
    
    async def unlock_all_users(self) -> Dict[str, Any]:
        """
        为所有用户追溯解锁成就
        
        Returns:
            {
                'total_users': int,
                'processed_users': int,
                'failed_users': int,
                'total_unlocked': int,
                'details': List[Dict],
                'errors': List[Dict]
            }
        """
        logger.info("Starting retroactive unlock for all users")
        
        try:
            # 获取所有用户
            users = self.db.query(User).all()
            logger.info(f"Found {len(users)} users to process")
            
            total_users = len(users)
            processed_users = 0
            failed_users = 0
            total_unlocked = 0
            details = []
            errors = []
            
            for user in users:
                try:
                    logger.debug(f"Processing retroactive unlock for user {user.id} ({user.username})")
                    
                    # 为每个用户执行追溯解锁
                    user_result = await self.unlock_for_user(user.id)
                    
                    processed_users += 1
                    total_unlocked += user_result['unlocked_count']
                    
                    # 只记录有解锁成就的用户详情
                    if user_result['unlocked_count'] > 0:
                        details.append({
                            'user_id': str(user.id),
                            'username': user.username,
                            'unlocked_count': user_result['unlocked_count'],
                            'unlocked_achievements': user_result['unlocked_achievements']
                        })
                    
                    # 记录用户级别的错误
                    if user_result.get('errors'):
                        errors.append({
                            'user_id': str(user.id),
                            'username': user.username,
                            'errors': user_result['errors']
                        })
                
                except Exception as e:
                    failed_users += 1
                    error_msg = f"Failed to process user {user.id} ({user.username}): {str(e)}"
                    logger.error(f"Error processing user {user.id}: {e}", exc_info=True)
                    errors.append({
                        'user_id': str(user.id),
                        'username': user.username,
                        'error': error_msg
                    })
                    # 继续处理其他用户
                    continue
            
            result = {
                'total_users': total_users,
                'processed_users': processed_users,
                'failed_users': failed_users,
                'total_unlocked': total_unlocked,
                'details': details,
                'errors': errors
            }
            
            logger.info(
                f"Retroactive unlock completed for all users: "
                f"{total_unlocked} achievements unlocked across {processed_users}/{total_users} users, "
                f"{failed_users} users failed"
            )
            
            return result
        
        except Exception as e:
            logger.error(f"Critical error during retroactive unlock for all users: {e}", exc_info=True)
            raise
    
    async def unlock_specific_achievement(self, achievement_id: UUID) -> Dict[str, Any]:
        """
        为所有符合条件的用户解锁特定成就
        用于新增成就后的批量解锁
        
        Args:
            achievement_id: 成就ID
        
        Returns:
            {
                'achievement_id': UUID,
                'achievement_name': str,
                'total_users': int,
                'unlocked_count': int,
                'failed_count': int,
                'user_ids': List[UUID],
                'errors': List[Dict]
            }
        """
        logger.info(f"Starting retroactive unlock for achievement {achievement_id}")
        
        try:
            # 获取成就定义
            achievement = self.db.query(Achievement).filter(
                Achievement.id == achievement_id
            ).first()
            
            if not achievement:
                error_msg = f"Achievement {achievement_id} not found"
                logger.error(error_msg)
                raise ValueError(error_msg)
            
            logger.info(f"Processing achievement '{achievement.name}' for all users")
            
            # 获取所有用户
            users = self.db.query(User).all()
            logger.info(f"Found {len(users)} users to check for achievement '{achievement.name}'")
            
            total_users = len(users)
            unlocked_count = 0
            failed_count = 0
            user_ids = []
            errors = []
            
            for user in users:
                try:
                    # 检查该用户是否应该解锁此成就
                    was_unlocked = await self.achievement_service.check_single_achievement(
                        user.id,
                        achievement_id
                    )
                    
                    if was_unlocked:
                        unlocked_count += 1
                        user_ids.append(str(user.id))
                        logger.info(f"Retroactively unlocked achievement '{achievement.name}' for user {user.id} ({user.username})")
                
                except Exception as e:
                    failed_count += 1
                    error_msg = f"Failed for user {user.username}: {str(e)}"
                    logger.error(f"Error checking achievement {achievement_id} for user {user.id}: {e}", exc_info=True)
                    errors.append({
                        'user_id': str(user.id),
                        'username': user.username,
                        'error': error_msg
                    })
                    # 继续处理其他用户
                    continue
            
            result = {
                'achievement_id': str(achievement_id),
                'achievement_name': achievement.name,
                'total_users': total_users,
                'unlocked_count': unlocked_count,
                'failed_count': failed_count,
                'user_ids': user_ids,
                'errors': errors
            }
            
            logger.info(
                f"Retroactive unlock completed for achievement '{achievement.name}': "
                f"unlocked for {unlocked_count}/{total_users} users, {failed_count} failures"
            )
            
            return result
        
        except Exception as e:
            logger.error(f"Critical error during retroactive unlock for achievement {achievement_id}: {e}", exc_info=True)
            raise
