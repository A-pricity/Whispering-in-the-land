"""
缓存预热模块

在系统启动或定时任务中预热热点数据缓存
"""
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import SessionLocal
from models import Poetry, User, Class, Achievement
from cache_service import cache_service
import logging

logger = logging.getLogger(__name__)


class CacheWarmer:
    """缓存预热器"""
    
    def __init__(self, db: Session = None):
        self.db = db or SessionLocal()
    
    def warm_popular_poetry(self, limit: int = 100):
        """
        预热热门诗词缓存
        
        Args:
            limit: 预热数量
        """
        logger.info(f"Warming popular poetry cache (limit={limit})...")
        
        try:
            # 查询最常被使用的诗词（基于练习题数量）
            from models import Exercise
            
            popular_poetry = self.db.query(
                Poetry,
                func.count(Exercise.id).label('exercise_count')
            ).outerjoin(
                Exercise,
                Poetry.id == Exercise.poetry_id
            ).group_by(
                Poetry.id
            ).order_by(
                func.count(Exercise.id).desc()
            ).limit(limit).all()
            
            warmed_count = 0
            for poetry, exercise_count in popular_poetry:
                poetry_data = {
                    "id": str(poetry.id),
                    "title": poetry.title,
                    "author": poetry.author,
                    "dynasty": poetry.dynasty,
                    "content": poetry.content,
                    "translation": poetry.translation,
                    "annotation": poetry.annotation,
                    "grade_level": poetry.grade_level.value if poetry.grade_level else None,
                    "textbook_version": poetry.textbook_version,
                    "user_id": str(poetry.user_id),
                    "created_at": poetry.created_at.isoformat() if poetry.created_at else None,
                    "exercise_count": exercise_count
                }
                
                if cache_service.set_poetry(str(poetry.id), poetry_data):
                    warmed_count += 1
            
            logger.info(f"Warmed {warmed_count} popular poetry entries")
            return warmed_count
            
        except Exception as e:
            logger.error(f"Error warming popular poetry cache: {e}")
            return 0
    
    def warm_active_users(self, limit: int = 100):
        """
        预热活跃用户缓存
        
        Args:
            limit: 预热数量
        """
        logger.info(f"Warming active users cache (limit={limit})...")
        
        try:
            # 查询最近活跃的用户（基于测验记录）
            from models import QuizRecord
            from datetime import datetime, timedelta
            
            recent_date = datetime.now() - timedelta(days=30)
            
            active_users = self.db.query(
                User,
                func.count(QuizRecord.id).label('quiz_count')
            ).outerjoin(
                QuizRecord,
                User.id == QuizRecord.user_id
            ).filter(
                QuizRecord.completed_at >= recent_date
            ).group_by(
                User.id
            ).order_by(
                func.count(QuizRecord.id).desc()
            ).limit(limit).all()
            
            warmed_count = 0
            for user, quiz_count in active_users:
                user_data = {
                    "id": str(user.id),
                    "username": user.username,
                    "email": user.email,
                    "role": user.role.value,
                    "avatar_url": user.avatar_url,
                    "created_at": user.created_at.isoformat() if user.created_at else None,
                    "quiz_count": quiz_count
                }
                
                if cache_service.set_user(str(user.id), user_data):
                    warmed_count += 1
            
            logger.info(f"Warmed {warmed_count} active user entries")
            return warmed_count
            
        except Exception as e:
            logger.error(f"Error warming active users cache: {e}")
            return 0
    
    def warm_all_achievements(self):
        """预热所有成就数据"""
        logger.info("Warming all achievements cache...")
        
        try:
            achievements = self.db.query(Achievement).all()
            
            achievements_data = []
            for achievement in achievements:
                achievements_data.append({
                    "id": str(achievement.id),
                    "name": achievement.name,
                    "description": achievement.description,
                    "icon_url": achievement.icon_url,
                    "trigger_condition": achievement.trigger_condition,
                    "points": achievement.points,
                    "created_at": achievement.created_at.isoformat() if achievement.created_at else None
                })
            
            # 缓存所有成就列表
            cache_key = "achievement:all"
            if cache_service.set(cache_key, achievements_data, ttl=cache_service.LONG_TTL):
                logger.info(f"Warmed {len(achievements_data)} achievements")
                return len(achievements_data)
            
            return 0
            
        except Exception as e:
            logger.error(f"Error warming achievements cache: {e}")
            return 0
    
    def warm_active_classes(self, limit: int = 50):
        """
        预热活跃班级缓存
        
        Args:
            limit: 预热数量
        """
        logger.info(f"Warming active classes cache (limit={limit})...")
        
        try:
            # 查询有学生的班级
            from models import ClassMembership, MembershipStatus
            
            active_classes = self.db.query(
                Class,
                func.count(ClassMembership.id).label('student_count')
            ).outerjoin(
                ClassMembership,
                Class.id == ClassMembership.class_id
            ).filter(
                ClassMembership.status == MembershipStatus.APPROVED
            ).group_by(
                Class.id
            ).order_by(
                func.count(ClassMembership.id).desc()
            ).limit(limit).all()
            
            warmed_count = 0
            for class_obj, student_count in active_classes:
                class_data = {
                    "id": str(class_obj.id),
                    "name": class_obj.name,
                    "description": class_obj.description,
                    "invite_code": class_obj.invite_code,
                    "teacher_id": str(class_obj.teacher_id),
                    "created_at": class_obj.created_at.isoformat() if class_obj.created_at else None,
                    "student_count": student_count
                }
                
                if cache_service.set_class(str(class_obj.id), class_data):
                    warmed_count += 1
            
            logger.info(f"Warmed {warmed_count} active class entries")
            return warmed_count
            
        except Exception as e:
            logger.error(f"Error warming active classes cache: {e}")
            return 0
    
    def warm_all(self):
        """预热所有热点数据"""
        logger.info("Starting full cache warming...")
        
        results = {
            "poetry": self.warm_popular_poetry(),
            "users": self.warm_active_users(),
            "achievements": self.warm_all_achievements(),
            "classes": self.warm_active_classes()
        }
        
        total = sum(results.values())
        logger.info(f"Cache warming complete: {total} entries warmed")
        logger.info(f"Details: {results}")
        
        return results


def warm_cache():
    """执行缓存预热"""
    warmer = CacheWarmer()
    return warmer.warm_all()


if __name__ == "__main__":
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("开始缓存预热...")
    results = warm_cache()
    print(f"\n缓存预热完成!")
    print(f"诗词: {results['poetry']} 条")
    print(f"用户: {results['users']} 条")
    print(f"成就: {results['achievements']} 条")
    print(f"班级: {results['classes']} 条")
    print(f"总计: {sum(results.values())} 条")
