"""
成就系统日志服务
提供日志查询、统计和监控功能
"""
from sqlalchemy.orm import Session
from sqlalchemy import and_, func, desc, text
from typing import Dict, Any, List, Optional
from uuid import UUID
from datetime import datetime, timedelta
import logging
import json

logger = logging.getLogger(__name__)


class AchievementLogEntry:
    """成就日志条目"""
    
    def __init__(
        self,
        timestamp: datetime,
        level: str,
        user_id: Optional[UUID],
        event_type: Optional[str],
        achievement_id: Optional[UUID],
        achievement_name: Optional[str],
        message: str,
        details: Optional[Dict[str, Any]] = None
    ):
        self.timestamp = timestamp
        self.level = level
        self.user_id = user_id
        self.event_type = event_type
        self.achievement_id = achievement_id
        self.achievement_name = achievement_name
        self.message = message
        self.details = details or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'level': self.level,
            'user_id': str(self.user_id) if self.user_id else None,
            'event_type': self.event_type,
            'achievement_id': str(self.achievement_id) if self.achievement_id else None,
            'achievement_name': self.achievement_name,
            'message': self.message,
            'details': self.details
        }


class AchievementLoggingService:
    """成就系统日志服务类"""
    
    # 日志级别
    LEVEL_INFO = "INFO"
    LEVEL_WARNING = "WARNING"
    LEVEL_ERROR = "ERROR"
    
    def __init__(self, db: Session):
        self.db = db
    
    def log_achievement_check(
        self,
        user_id: UUID,
        event_type: str,
        success: bool,
        details: Optional[Dict[str, Any]] = None
    ):
        """
        记录成就检查日志
        
        Args:
            user_id: 用户ID
            event_type: 事件类型
            success: 是否成功
            details: 详细信息
        """
        try:
            level = self.LEVEL_INFO if success else self.LEVEL_ERROR
            message = f"Achievement check {'succeeded' if success else 'failed'} for event: {event_type}"
            
            logger.log(
                logging.INFO if success else logging.ERROR,
                f"[AchievementSystem] {message} - User: {user_id}",
                extra={
                    'user_id': str(user_id),
                    'event_type': event_type,
                    'details': details
                }
            )
        except Exception as e:
            logger.error(f"Failed to log achievement check: {e}")
    
    def log_achievement_unlock(
        self,
        user_id: UUID,
        achievement_id: UUID,
        achievement_name: str,
        success: bool,
        notification_sent: bool = False,
        details: Optional[Dict[str, Any]] = None
    ):
        """
        记录成就解锁日志
        
        Args:
            user_id: 用户ID
            achievement_id: 成就ID
            achievement_name: 成就名称
            success: 是否成功解锁
            notification_sent: 是否成功发送通知
            details: 详细信息
        """
        try:
            if success:
                level = self.LEVEL_INFO
                message = f"Achievement '{achievement_name}' unlocked for user {user_id}"
                if not notification_sent:
                    message += " (notification failed)"
                    level = self.LEVEL_WARNING
            else:
                level = self.LEVEL_ERROR
                message = f"Failed to unlock achievement '{achievement_name}' for user {user_id}"
            
            logger.log(
                logging.INFO if success else logging.ERROR,
                f"[AchievementSystem] {message}",
                extra={
                    'user_id': str(user_id),
                    'achievement_id': str(achievement_id),
                    'achievement_name': achievement_name,
                    'notification_sent': notification_sent,
                    'details': details
                }
            )
        except Exception as e:
            logger.error(f"Failed to log achievement unlock: {e}")
    
    def log_progress_update(
        self,
        user_id: UUID,
        achievement_id: UUID,
        achievement_name: str,
        old_progress: int,
        new_progress: int,
        success: bool,
        details: Optional[Dict[str, Any]] = None
    ):
        """
        记录进度更新日志
        
        Args:
            user_id: 用户ID
            achievement_id: 成就ID
            achievement_name: 成就名称
            old_progress: 旧进度
            new_progress: 新进度
            success: 是否成功
            details: 详细信息
        """
        try:
            level = self.LEVEL_INFO if success else self.LEVEL_ERROR
            message = f"Progress updated for achievement '{achievement_name}': {old_progress}% -> {new_progress}%"
            
            logger.log(
                logging.INFO if success else logging.ERROR,
                f"[AchievementSystem] {message} - User: {user_id}",
                extra={
                    'user_id': str(user_id),
                    'achievement_id': str(achievement_id),
                    'achievement_name': achievement_name,
                    'old_progress': old_progress,
                    'new_progress': new_progress,
                    'details': details
                }
            )
        except Exception as e:
            logger.error(f"Failed to log progress update: {e}")
    
    def log_retroactive_unlock(
        self,
        admin_id: UUID,
        target_user_id: Optional[UUID],
        unlocked_count: int,
        success: bool,
        details: Optional[Dict[str, Any]] = None
    ):
        """
        记录追溯解锁日志
        
        Args:
            admin_id: 管理员ID
            target_user_id: 目标用户ID（None表示全部用户）
            unlocked_count: 解锁数量
            success: 是否成功
            details: 详细信息
        """
        try:
            level = self.LEVEL_INFO if success else self.LEVEL_ERROR
            target = f"user {target_user_id}" if target_user_id else "all users"
            message = f"Retroactive unlock for {target}: {unlocked_count} achievements unlocked"
            
            logger.log(
                logging.INFO if success else logging.ERROR,
                f"[AchievementSystem] {message} - Admin: {admin_id}",
                extra={
                    'admin_id': str(admin_id),
                    'target_user_id': str(target_user_id) if target_user_id else None,
                    'unlocked_count': unlocked_count,
                    'details': details
                }
            )
        except Exception as e:
            logger.error(f"Failed to log retroactive unlock: {e}")
    
    def log_error(
        self,
        operation: str,
        error_message: str,
        user_id: Optional[UUID] = None,
        achievement_id: Optional[UUID] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        """
        记录错误日志
        
        Args:
            operation: 操作名称
            error_message: 错误消息
            user_id: 用户ID（可选）
            achievement_id: 成就ID（可选）
            details: 详细信息
        """
        try:
            logger.error(
                f"[AchievementSystem] Error in {operation}: {error_message}",
                extra={
                    'operation': operation,
                    'user_id': str(user_id) if user_id else None,
                    'achievement_id': str(achievement_id) if achievement_id else None,
                    'details': details
                }
            )
        except Exception as e:
            logger.error(f"Failed to log error: {e}")
    
    def get_recent_logs(
        self,
        limit: int = 100,
        level: Optional[str] = None,
        user_id: Optional[UUID] = None,
        hours: int = 24
    ) -> List[Dict[str, Any]]:
        """
        获取最近的日志（从应用日志文件中读取）
        
        注意：这是一个简化实现，实际生产环境应该使用专门的日志管理系统
        
        Args:
            limit: 返回的日志条数
            level: 日志级别过滤
            user_id: 用户ID过滤
            hours: 时间范围（小时）
        
        Returns:
            日志列表
        """
        try:
            # 这里返回模拟数据，实际应该从日志文件或日志系统中读取
            # 在生产环境中，建议使用 ELK、Splunk 等专业日志系统
            
            logs = []
            
            # 从 Python logging 获取最近的日志
            # 注意：这需要配置 logging handler 来存储日志
            
            logger.info(f"Fetching recent logs: limit={limit}, level={level}, user_id={user_id}, hours={hours}")
            
            # 返回提示信息
            return [{
                'timestamp': datetime.utcnow().isoformat(),
                'level': 'INFO',
                'message': 'Log query feature requires log aggregation system (ELK, Splunk, etc.)',
                'note': 'Check application log files in logs/ directory for detailed achievement system logs'
            }]
        
        except Exception as e:
            logger.error(f"Failed to fetch recent logs: {e}")
            return []
    
    def get_error_statistics(self, hours: int = 24) -> Dict[str, Any]:
        """
        获取错误统计
        
        Args:
            hours: 时间范围（小时）
        
        Returns:
            错误统计信息
        """
        try:
            # 这是一个简化实现
            # 实际应该从日志系统或数据库中统计
            
            logger.info(f"Fetching error statistics for last {hours} hours")
            
            return {
                'time_range_hours': hours,
                'total_errors': 0,
                'error_types': {},
                'affected_users': 0,
                'note': 'Error statistics require log aggregation system. Check logs/ directory for details.'
            }
        
        except Exception as e:
            logger.error(f"Failed to fetch error statistics: {e}")
            return {
                'error': str(e)
            }
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """
        获取系统指标
        
        Returns:
            系统指标信息
        """
        try:
            from models import Achievement, UserAchievement, User
            
            # 统计基本指标
            total_achievements = self.db.query(func.count(Achievement.id)).scalar() or 0
            total_users = self.db.query(func.count(User.id)).scalar() or 0
            
            total_unlocked = self.db.query(func.count(UserAchievement.id)).filter(
                UserAchievement.progress == 100
            ).scalar() or 0
            
            in_progress = self.db.query(func.count(UserAchievement.id)).filter(
                and_(
                    UserAchievement.progress > 0,
                    UserAchievement.progress < 100
                )
            ).scalar() or 0
            
            # 计算最近24小时的解锁数量
            recent_unlocked = self.db.query(func.count(UserAchievement.id)).filter(
                and_(
                    UserAchievement.progress == 100,
                    UserAchievement.unlocked_at >= datetime.utcnow() - timedelta(hours=24)
                )
            ).scalar() or 0
            
            # 计算平均解锁率
            avg_unlock_rate = 0
            if total_users > 0 and total_achievements > 0:
                avg_unlock_rate = round((total_unlocked / (total_users * total_achievements)) * 100, 2)
            
            return {
                'timestamp': datetime.utcnow().isoformat(),
                'total_achievements': total_achievements,
                'total_users': total_users,
                'total_unlocked': total_unlocked,
                'in_progress': in_progress,
                'recent_unlocked_24h': recent_unlocked,
                'average_unlock_rate': avg_unlock_rate,
                'status': 'operational'
            }
        
        except Exception as e:
            logger.error(f"Failed to fetch system metrics: {e}")
            return {
                'error': str(e),
                'status': 'error'
            }


# 全局日志服务实例创建辅助函数
def get_logging_service(db: Session) -> AchievementLoggingService:
    """获取日志服务实例"""
    return AchievementLoggingService(db)
