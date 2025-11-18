"""
完整的成就系统迁移脚本

此脚本执行以下操作：
1. 为现有 UserAchievement 记录填充 progress 字段
2. 添加新的成就定义到数据库
3. 可选：执行追溯解锁

使用方式：
  python migrate_achievements_complete.py              # 仅迁移数据，不执行追溯解锁
  python migrate_achievements_complete.py --unlock     # 迁移数据并执行追溯解锁
"""
import asyncio
import argparse
import sys
from sqlalchemy.orm import Session
from database import SessionLocal, engine
from models import Achievement, UserAchievement, User
from retroactive_unlock_service import RetroactiveUnlockService
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def print_section(title: str):
    """打印章节标题"""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80 + "\n")


def migrate_progress_field(db: Session) -> dict:
    """
    步骤1: 为现有 UserAchievement 记录填充 progress 字段
    """
    print_section("Step 1: Migrate Achievement Progress Field")
    
    try:
        # 查询所有已解锁的成就
        achievements = db.query(UserAchievement).filter(
            UserAchievement.unlocked_at.isnot(None)
        ).all()
        
        updated_count = 0
        for achievement in achievements:
            if achievement.progress is None or achievement.progress < 100:
                achievement.progress = 100
                updated_count += 1
        
        db.commit()
        
        # 验证
        total_records = db.query(UserAchievement).count()
        unlocked_records = db.query(UserAchievement).filter(
            UserAchievement.unlocked_at.isnot(None)
        ).count()
        
        result = {
            'success': True,
            'updated_count': updated_count,
            'total_records': total_records,
            'unlocked_records': unlocked_records
        }
        
        print(f"✓ Updated {updated_count} achievement records")
        print(f"  Total records: {total_records}")
        print(f"  Unlocked records: {unlocked_records}")
        
        return result
        
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to migrate progress field: {e}", exc_info=True)
        print(f"✗ Failed to migrate progress field: {e}")
        return {'success': False, 'error': str(e)}


def add_new_achievements(db: Session) -> dict:
    """
    步骤2: 添加新的成就定义
    """
    print_section("Step 2: Add New Achievement Definitions")
    
    new_achievements = [
        # 课程设计相关成就
        {
            "name": "课程设计新手",
            "description": "创建第一个课程设计",
            "icon_url": "✏️",
            "trigger_condition": {
                "event_type": "material_generated",
                "threshold": 1,
                "category": "course_design"
            },
            "points": 10
        },
        {
            "name": "课程设计师",
            "description": "创建10个课程设计",
            "icon_url": "📐",
            "trigger_condition": {
                "event_type": "material_generated",
                "threshold": 10,
                "category": "course_design"
            },
            "points": 50
        },
        {
            "name": "课程设计大师",
            "description": "创建50个课程设计",
            "icon_url": "🎨",
            "trigger_condition": {
                "event_type": "material_generated",
                "threshold": 50,
                "category": "course_design"
            },
            "points": 150
        },
        # 诗词意境图像相关成就
        {
            "name": "意境画师",
            "description": "生成第一张诗词意境图像",
            "icon_url": "🖼️",
            "trigger_condition": {
                "event_type": "image_generated",
                "threshold": 1
            },
            "points": 10
        },
        {
            "name": "艺术创作者",
            "description": "生成10张诗词意境图像",
            "icon_url": "🎨",
            "trigger_condition": {
                "event_type": "image_generated",
                "threshold": 10
            },
            "points": 50
        },
        {
            "name": "意境大师",
            "description": "生成50张诗词意境图像",
            "icon_url": "🖌️",
            "trigger_condition": {
                "event_type": "image_generated",
                "threshold": 50
            },
            "points": 150
        },
        {
            "name": "艺术宗师",
            "description": "生成200张诗词意境图像",
            "icon_url": "🏅",
            "trigger_condition": {
                "event_type": "image_generated",
                "threshold": 200
            },
            "points": 500
        },
        # 测验创建相关成就
        {
            "name": "出题新手",
            "description": "创建第一个测验",
            "icon_url": "📝",
            "trigger_condition": {
                "event_type": "quiz_created",
                "threshold": 1
            },
            "points": 10
        },
        {
            "name": "出题达人",
            "description": "创建10个测验",
            "icon_url": "✍️",
            "trigger_condition": {
                "event_type": "quiz_created",
                "threshold": 10
            },
            "points": 50
        },
        {
            "name": "出题专家",
            "description": "创建50个测验",
            "icon_url": "📋",
            "trigger_condition": {
                "event_type": "quiz_created",
                "threshold": 50
            },
            "points": 150
        },
        {
            "name": "出题大师",
            "description": "创建100个测验",
            "icon_url": "🎖️",
            "trigger_condition": {
                "event_type": "quiz_created",
                "threshold": 100
            },
            "points": 300
        }
    ]
    
    try:
        created_count = 0
        skipped_count = 0
        created_achievements = []
        
        for achievement_data in new_achievements:
            # 检查是否已存在
            existing = db.query(Achievement).filter(
                Achievement.name == achievement_data["name"]
            ).first()
            
            if not existing:
                achievement = Achievement(**achievement_data)
                db.add(achievement)
                created_count += 1
                created_achievements.append(achievement_data["name"])
                logger.info(f"Created achievement: {achievement_data['name']}")
            else:
                skipped_count += 1
                logger.info(f"Achievement already exists: {achievement_data['name']}")
        
        db.commit()
        
        result = {
            'success': True,
            'created_count': created_count,
            'skipped_count': skipped_count,
            'total': len(new_achievements),
            'created_achievements': created_achievements
        }
        
        print(f"✓ Created {created_count} new achievements")
        print(f"  Skipped {skipped_count} existing achievements")
        print(f"  Total processed: {len(new_achievements)}")
        
        if created_achievements:
            print("\n  New achievements:")
            for name in created_achievements:
                print(f"    - {name}")
        
        return result
        
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to add new achievements: {e}", exc_info=True)
        print(f"✗ Failed to add new achievements: {e}")
        return {'success': False, 'error': str(e)}


async def run_retroactive_unlock(db: Session) -> dict:
    """
    步骤3: 执行追溯解锁（可选）
    """
    print_section("Step 3: Run Retroactive Unlock (Optional)")
    
    try:
        service = RetroactiveUnlockService(db)
        
        print("Starting retroactive unlock for all users...")
        print("This may take a while...\n")
        
        result = await service.unlock_all_users()
        
        print(f"\n✓ Retroactive unlock completed")
        print(f"  Total users: {result['total_users']}")
        print(f"  Processed users: {result['processed_users']}")
        print(f"  Failed users: {result['failed_users']}")
        print(f"  Total unlocked achievements: {result['total_unlocked']}")
        
        if result['details']:
            print(f"\n  Users with new achievements: {len(result['details'])}")
            for detail in result['details'][:5]:  # 只显示前5个
                print(f"    - {detail['username']}: {detail['unlocked_count']} achievements")
            if len(result['details']) > 5:
                print(f"    ... and {len(result['details']) - 5} more users")
        
        if result['errors']:
            print(f"\n  Errors: {len(result['errors'])}")
        
        return result
        
    except Exception as e:
        logger.error(f"Failed to run retroactive unlock: {e}", exc_info=True)
        print(f"✗ Failed to run retroactive unlock: {e}")
        return {'success': False, 'error': str(e)}


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="Complete Achievement System Migration Script",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        '--unlock',
        action='store_true',
        help='Run retroactive unlock after migration'
    )
    
    parser.add_argument(
        '--skip-progress',
        action='store_true',
        help='Skip progress field migration'
    )
    
    parser.add_argument(
        '--skip-achievements',
        action='store_true',
        help='Skip adding new achievements'
    )
    
    args = parser.parse_args()
    
    print("\n" + "=" * 80)
    print("Achievement System Migration Script".center(80))
    print("=" * 80)
    
    db = SessionLocal()
    results = {}
    
    try:
        # 步骤1: 迁移 progress 字段
        if not args.skip_progress:
            results['progress_migration'] = migrate_progress_field(db)
            if not results['progress_migration']['success']:
                print("\n✗ Migration failed at step 1")
                return
        else:
            print_section("Step 1: Skipped (--skip-progress)")
        
        # 步骤2: 添加新成就
        if not args.skip_achievements:
            results['new_achievements'] = add_new_achievements(db)
            if not results['new_achievements']['success']:
                print("\n✗ Migration failed at step 2")
                return
        else:
            print_section("Step 2: Skipped (--skip-achievements)")
        
        # 步骤3: 追溯解锁（可选）
        if args.unlock:
            results['retroactive_unlock'] = await run_retroactive_unlock(db)
        else:
            print_section("Step 3: Skipped (use --unlock to enable)")
            print("To run retroactive unlock later, use:")
            print("  python run_retroactive_unlock.py --all")
        
        # 打印总结
        print_section("Migration Summary")
        
        if 'progress_migration' in results:
            print(f"Progress Migration:")
            print(f"  ✓ Updated {results['progress_migration']['updated_count']} records")
        
        if 'new_achievements' in results:
            print(f"\nNew Achievements:")
            print(f"  ✓ Created {results['new_achievements']['created_count']} achievements")
        
        if 'retroactive_unlock' in results:
            print(f"\nRetroactive Unlock:")
            print(f"  ✓ Unlocked {results['retroactive_unlock']['total_unlocked']} achievements")
            print(f"  ✓ Processed {results['retroactive_unlock']['processed_users']} users")
        
        print("\n" + "=" * 80)
        print("Migration completed successfully!".center(80))
        print("=" * 80 + "\n")
        
    except Exception as e:
        logger.error(f"Migration failed: {e}", exc_info=True)
        print(f"\n✗ Migration failed: {e}\n")
        sys.exit(1)
    
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(main())
