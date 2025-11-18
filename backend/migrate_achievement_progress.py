"""
数据库迁移脚本：为现有 UserAchievement 记录填充 progress 字段

此脚本将所有已解锁的成就（unlocked_at 不为空）的 progress 设置为 100
"""
from sqlalchemy.orm import Session
from database import SessionLocal, engine
from models import UserAchievement
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def migrate_achievement_progress(db: Session):
    """
    为现有的 UserAchievement 记录填充 progress 字段
    
    逻辑：
    - 所有已解锁的成就（unlocked_at 不为空）progress 设置为 100
    - 如果 progress 已经有值，则不修改
    """
    try:
        # 查询所有 progress 为 NULL 或 0 的已解锁成就
        achievements = db.query(UserAchievement).filter(
            UserAchievement.unlocked_at.isnot(None)
        ).all()
        
        updated_count = 0
        for achievement in achievements:
            # 如果 progress 为 None 或小于 100，设置为 100
            if achievement.progress is None or achievement.progress < 100:
                achievement.progress = 100
                updated_count += 1
        
        db.commit()
        logger.info(f"Successfully updated {updated_count} achievement records")
        return updated_count
        
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to migrate achievement progress: {e}")
        raise


def verify_migration(db: Session):
    """验证迁移结果"""
    try:
        # 检查是否还有已解锁但 progress 不是 100 的记录
        invalid_records = db.query(UserAchievement).filter(
            UserAchievement.unlocked_at.isnot(None),
            UserAchievement.progress != 100
        ).count()
        
        if invalid_records > 0:
            logger.warning(f"Found {invalid_records} invalid records after migration")
            return False
        
        # 统计总记录数
        total_records = db.query(UserAchievement).count()
        unlocked_records = db.query(UserAchievement).filter(
            UserAchievement.unlocked_at.isnot(None)
        ).count()
        
        logger.info(f"Migration verification passed:")
        logger.info(f"  Total achievement records: {total_records}")
        logger.info(f"  Unlocked records: {unlocked_records}")
        logger.info(f"  All unlocked records have progress = 100")
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to verify migration: {e}")
        return False


if __name__ == "__main__":
    db = SessionLocal()
    try:
        print("=" * 60)
        print("Achievement Progress Migration Script")
        print("=" * 60)
        print()
        
        # 执行迁移
        print("Starting migration...")
        updated_count = migrate_achievement_progress(db)
        print(f"✓ Successfully updated {updated_count} achievement records")
        print()
        
        # 验证迁移
        print("Verifying migration...")
        if verify_migration(db):
            print("✓ Migration verification passed")
        else:
            print("✗ Migration verification failed")
        
        print()
        print("=" * 60)
        print("Migration completed")
        print("=" * 60)
        
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        print(f"✗ Migration failed: {e}")
    finally:
        db.close()
