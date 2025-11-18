"""
数据库迁移脚本：填充 UserAchievement 表的 progress 字段

此脚本用于为现有的 UserAchievement 记录填充 progress 字段。
对于已解锁的成就（有 unlocked_at 时间戳），将 progress 设置为 100。
对于未解锁的成就，保持 progress 为 0 或当前值。

运行方式：
    python migrate_user_achievement_progress.py
"""
from sqlalchemy.orm import Session
from database import SessionLocal, engine
from models import UserAchievement
import logging
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def migrate_progress_field(db: Session) -> dict:
    """
    为现有 UserAchievement 记录填充 progress 字段
    
    Returns:
        {
            'total_records': int,
            'updated_records': int,
            'already_correct': int,
            'errors': List[str]
        }
    """
    logger.info("Starting UserAchievement progress field migration")
    
    try:
        # 获取所有 UserAchievement 记录
        user_achievements = db.query(UserAchievement).all()
        total_records = len(user_achievements)
        
        logger.info(f"Found {total_records} UserAchievement records to process")
        
        updated_records = 0
        already_correct = 0
        errors = []
        
        for ua in user_achievements:
            try:
                # 检查当前 progress 值
                current_progress = ua.progress if ua.progress is not None else 0
                
                # 如果有 unlocked_at 时间戳，说明已解锁，progress 应该是 100
                if ua.unlocked_at is not None:
                    if current_progress != 100:
                        ua.progress = 100
                        updated_records += 1
                        logger.debug(
                            f"Updated UserAchievement {ua.id}: "
                            f"user_id={ua.user_id}, achievement_id={ua.achievement_id}, "
                            f"progress: {current_progress} -> 100"
                        )
                    else:
                        already_correct += 1
                else:
                    # 未解锁的成就，如果 progress 为 None，设置为 0
                    if current_progress is None:
                        ua.progress = 0
                        updated_records += 1
                        logger.debug(
                            f"Updated UserAchievement {ua.id}: "
                            f"user_id={ua.user_id}, achievement_id={ua.achievement_id}, "
                            f"progress: None -> 0"
                        )
                    else:
                        already_correct += 1
            
            except Exception as e:
                error_msg = f"Error processing UserAchievement {ua.id}: {str(e)}"
                logger.error(error_msg, exc_info=True)
                errors.append(error_msg)
                continue
        
        # 提交所有更改
        if updated_records > 0:
            db.commit()
            logger.info(f"Committed {updated_records} updates to database")
        
        result = {
            'total_records': total_records,
            'updated_records': updated_records,
            'already_correct': already_correct,
            'errors': errors
        }
        
        logger.info(
            f"Migration completed: "
            f"{updated_records} records updated, "
            f"{already_correct} records already correct, "
            f"{len(errors)} errors"
        )
        
        return result
    
    except Exception as e:
        logger.error(f"Critical error during migration: {e}", exc_info=True)
        db.rollback()
        raise


def verify_migration(db: Session) -> dict:
    """
    验证迁移结果
    
    Returns:
        {
            'total_records': int,
            'unlocked_with_100_progress': int,
            'unlocked_without_100_progress': int,
            'not_unlocked_with_progress': int,
            'not_unlocked_without_progress': int
        }
    """
    logger.info("Verifying migration results")
    
    user_achievements = db.query(UserAchievement).all()
    
    total_records = len(user_achievements)
    unlocked_with_100 = 0
    unlocked_without_100 = 0
    not_unlocked_with_progress = 0
    not_unlocked_without_progress = 0
    
    for ua in user_achievements:
        if ua.unlocked_at is not None:
            if ua.progress == 100:
                unlocked_with_100 += 1
            else:
                unlocked_without_100 += 1
                logger.warning(
                    f"Inconsistent record: UserAchievement {ua.id} "
                    f"has unlocked_at but progress={ua.progress}"
                )
        else:
            if ua.progress and ua.progress > 0:
                not_unlocked_with_progress += 1
            else:
                not_unlocked_without_progress += 1
    
    result = {
        'total_records': total_records,
        'unlocked_with_100_progress': unlocked_with_100,
        'unlocked_without_100_progress': unlocked_without_100,
        'not_unlocked_with_progress': not_unlocked_with_progress,
        'not_unlocked_without_progress': not_unlocked_without_progress
    }
    
    logger.info(f"Verification results: {result}")
    
    return result


if __name__ == "__main__":
    print("=" * 80)
    print("UserAchievement Progress Field Migration")
    print("=" * 80)
    print()
    
    db = SessionLocal()
    try:
        # 执行迁移
        print("Step 1: Migrating progress field...")
        migration_result = migrate_progress_field(db)
        
        print(f"\n✓ Migration completed:")
        print(f"  - Total records: {migration_result['total_records']}")
        print(f"  - Updated records: {migration_result['updated_records']}")
        print(f"  - Already correct: {migration_result['already_correct']}")
        
        if migration_result['errors']:
            print(f"  - Errors: {len(migration_result['errors'])}")
            print("\nError details:")
            for error in migration_result['errors'][:10]:  # 只显示前10个错误
                print(f"    - {error}")
            if len(migration_result['errors']) > 10:
                print(f"    ... and {len(migration_result['errors']) - 10} more errors")
        
        # 验证迁移结果
        print("\nStep 2: Verifying migration...")
        verification_result = verify_migration(db)
        
        print(f"\n✓ Verification completed:")
        print(f"  - Total records: {verification_result['total_records']}")
        print(f"  - Unlocked with progress=100: {verification_result['unlocked_with_100_progress']}")
        print(f"  - Unlocked without progress=100: {verification_result['unlocked_without_100_progress']}")
        print(f"  - Not unlocked with progress>0: {verification_result['not_unlocked_with_progress']}")
        print(f"  - Not unlocked with progress=0: {verification_result['not_unlocked_without_progress']}")
        
        if verification_result['unlocked_without_100_progress'] > 0:
            print("\n⚠ Warning: Some unlocked achievements don't have progress=100")
            print("  This may indicate a problem with the migration.")
        else:
            print("\n✓ All unlocked achievements have progress=100")
        
        print("\n" + "=" * 80)
        print("Migration completed successfully!")
        print("=" * 80)
    
    except Exception as e:
        print(f"\n✗ Migration failed: {e}")
        logger.error(f"Migration failed: {e}", exc_info=True)
    
    finally:
        db.close()
