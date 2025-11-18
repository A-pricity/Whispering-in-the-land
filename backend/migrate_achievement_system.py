"""
成就系统完整迁移脚本

此脚本按顺序执行以下操作：
1. 填充 UserAchievement 表的 progress 字段
2. 添加新的成就定义到数据库
3. 为所有用户执行追溯解锁

这是一个一站式迁移脚本，用于完成成就系统增强的所有数据库迁移工作。

运行方式：
    python migrate_achievement_system.py
    
    # 跳过追溯解锁（仅迁移数据）
    python migrate_achievement_system.py --skip-unlock
    
    # 仅执行追溯解锁（假设已完成前两步）
    python migrate_achievement_system.py --unlock-only
"""
import asyncio
import argparse
import sys
from sqlalchemy.orm import Session
from database import SessionLocal
import logging
from datetime import datetime

# 导入各个迁移模块
from migrate_user_achievement_progress import migrate_progress_field, verify_migration
from add_new_achievement_definitions import add_new_achievements, verify_achievements
from retroactive_unlock_service import RetroactiveUnlockService

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def run_full_migration(db: Session, skip_unlock: bool = False) -> dict:
    """
    执行完整的成就系统迁移
    
    Args:
        db: 数据库会话
        skip_unlock: 是否跳过追溯解锁
    
    Returns:
        {
            'step1_progress': dict,
            'step2_achievements': dict,
            'step3_unlock': dict or None,
            'success': bool,
            'errors': List[str]
        }
    """
    logger.info("Starting full achievement system migration")
    print("\n" + "=" * 80)
    print("Achievement System Migration")
    print("=" * 80)
    print(f"Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    errors = []
    results = {
        'step1_progress': None,
        'step2_achievements': None,
        'step3_unlock': None,
        'success': False,
        'errors': []
    }
    
    try:
        # Step 1: 迁移 progress 字段
        print("\n" + "-" * 80)
        print("STEP 1: Migrating UserAchievement progress field")
        print("-" * 80)
        
        try:
            progress_result = migrate_progress_field(db)
            results['step1_progress'] = progress_result
            
            print(f"\n✓ Step 1 completed:")
            print(f"  - Total records: {progress_result['total_records']}")
            print(f"  - Updated: {progress_result['updated_records']}")
            print(f"  - Already correct: {progress_result['already_correct']}")
            
            if progress_result['errors']:
                print(f"  - Errors: {len(progress_result['errors'])}")
                errors.extend(progress_result['errors'])
            
            # 验证
            verification = verify_migration(db)
            if verification['unlocked_without_100_progress'] > 0:
                error_msg = f"Step 1 verification failed: {verification['unlocked_without_100_progress']} unlocked achievements without progress=100"
                logger.error(error_msg)
                errors.append(error_msg)
            else:
                print("  ✓ Verification passed")
        
        except Exception as e:
            error_msg = f"Step 1 failed: {str(e)}"
            logger.error(error_msg, exc_info=True)
            errors.append(error_msg)
            raise
        
        # Step 2: 添加新成就定义
        print("\n" + "-" * 80)
        print("STEP 2: Adding new achievement definitions")
        print("-" * 80)
        
        try:
            achievement_result = add_new_achievements(db)
            results['step2_achievements'] = achievement_result
            
            print(f"\n✓ Step 2 completed:")
            print(f"  - Total to add: {achievement_result['total_achievements']}")
            print(f"  - Added: {achievement_result['added_achievements']}")
            print(f"  - Already existed: {achievement_result['existing_achievements']}")
            
            if achievement_result['added_names']:
                print(f"\n  New achievements added:")
                for name in achievement_result['added_names']:
                    print(f"    - {name}")
            
            if achievement_result['errors']:
                print(f"  - Errors: {len(achievement_result['errors'])}")
                errors.extend(achievement_result['errors'])
            
            # 验证
            verification = verify_achievements(db)
            if verification['missing_achievements']:
                error_msg = f"Step 2 verification failed: {len(verification['missing_achievements'])} achievements missing"
                logger.error(error_msg)
                errors.append(error_msg)
            else:
                print("  ✓ Verification passed")
        
        except Exception as e:
            error_msg = f"Step 2 failed: {str(e)}"
            logger.error(error_msg, exc_info=True)
            errors.append(error_msg)
            raise
        
        # Step 3: 追溯解锁
        if not skip_unlock:
            print("\n" + "-" * 80)
            print("STEP 3: Executing retroactive unlock for all users")
            print("-" * 80)
            print("\nThis may take a while depending on the number of users...")
            
            try:
                service = RetroactiveUnlockService(db)
                unlock_result = await service.unlock_all_users()
                results['step3_unlock'] = unlock_result
                
                print(f"\n✓ Step 3 completed:")
                print(f"  - Total users: {unlock_result['total_users']}")
                print(f"  - Processed: {unlock_result['processed_users']}")
                print(f"  - Failed: {unlock_result['failed_users']}")
                print(f"  - Total achievements unlocked: {unlock_result['total_unlocked']}")
                
                if unlock_result['details']:
                    print(f"\n  Users with newly unlocked achievements: {len(unlock_result['details'])}")
                    for detail in unlock_result['details'][:10]:  # 显示前10个
                        print(f"    - {detail['username']}: {detail['unlocked_count']} achievements")
                    if len(unlock_result['details']) > 10:
                        print(f"    ... and {len(unlock_result['details']) - 10} more users")
                
                if unlock_result['errors']:
                    print(f"  - Errors: {len(unlock_result['errors'])}")
                    for error in unlock_result['errors'][:5]:  # 显示前5个错误
                        print(f"    - {error.get('username', 'unknown')}: {error.get('error', 'Unknown error')}")
                    if len(unlock_result['errors']) > 5:
                        print(f"    ... and {len(unlock_result['errors']) - 5} more errors")
            
            except Exception as e:
                error_msg = f"Step 3 failed: {str(e)}"
                logger.error(error_msg, exc_info=True)
                errors.append(error_msg)
                raise
        else:
            print("\n" + "-" * 80)
            print("STEP 3: Skipped (--skip-unlock flag)")
            print("-" * 80)
        
        # 所有步骤完成
        results['success'] = True
        results['errors'] = errors
        
        return results
    
    except Exception as e:
        results['success'] = False
        results['errors'] = errors
        logger.error(f"Migration failed: {e}", exc_info=True)
        return results


async def run_unlock_only(db: Session) -> dict:
    """
    仅执行追溯解锁（假设已完成前两步）
    
    Returns:
        {
            'unlock_result': dict,
            'success': bool,
            'errors': List[str]
        }
    """
    logger.info("Starting retroactive unlock only")
    print("\n" + "=" * 80)
    print("Achievement System - Retroactive Unlock Only")
    print("=" * 80)
    print(f"Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    try:
        service = RetroactiveUnlockService(db)
        unlock_result = await service.unlock_all_users()
        
        print(f"\n✓ Retroactive unlock completed:")
        print(f"  - Total users: {unlock_result['total_users']}")
        print(f"  - Processed: {unlock_result['processed_users']}")
        print(f"  - Failed: {unlock_result['failed_users']}")
        print(f"  - Total achievements unlocked: {unlock_result['total_unlocked']}")
        
        if unlock_result['details']:
            print(f"\n  Users with newly unlocked achievements: {len(unlock_result['details'])}")
            for detail in unlock_result['details'][:20]:  # 显示前20个
                print(f"    - {detail['username']}: {detail['unlocked_count']} achievements")
                if detail['unlocked_achievements']:
                    for ach in detail['unlocked_achievements'][:3]:  # 每个用户显示前3个
                        print(f"        • {ach}")
                    if len(detail['unlocked_achievements']) > 3:
                        print(f"        ... and {len(detail['unlocked_achievements']) - 3} more")
            if len(unlock_result['details']) > 20:
                print(f"    ... and {len(unlock_result['details']) - 20} more users")
        
        errors = []
        if unlock_result['errors']:
            print(f"\n  ⚠ Errors occurred: {len(unlock_result['errors'])}")
            for error in unlock_result['errors'][:10]:  # 显示前10个错误
                print(f"    - {error.get('username', 'unknown')}: {error.get('error', 'Unknown error')}")
            if len(unlock_result['errors']) > 10:
                print(f"    ... and {len(unlock_result['errors']) - 10} more errors")
            errors = [f"{e.get('username', 'unknown')}: {e.get('error', 'Unknown error')}" 
                     for e in unlock_result['errors']]
        
        return {
            'unlock_result': unlock_result,
            'success': True,
            'errors': errors
        }
    
    except Exception as e:
        logger.error(f"Retroactive unlock failed: {e}", exc_info=True)
        return {
            'unlock_result': None,
            'success': False,
            'errors': [str(e)]
        }


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='Execute full achievement system migration',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
This script performs the following operations in order:
1. Fill progress field in UserAchievement table
2. Add new achievement definitions to database
3. Execute retroactive unlock for all users

Examples:
  # Run full migration
  python migrate_achievement_system.py
  
  # Run migration but skip retroactive unlock
  python migrate_achievement_system.py --skip-unlock
  
  # Only run retroactive unlock (assumes steps 1-2 are done)
  python migrate_achievement_system.py --unlock-only
        """
    )
    
    parser.add_argument('--skip-unlock', action='store_true',
                        help='Skip retroactive unlock (only migrate data)')
    parser.add_argument('--unlock-only', action='store_true',
                        help='Only execute retroactive unlock (assumes steps 1-2 are done)')
    
    args = parser.parse_args()
    
    # 检查互斥参数
    if args.skip_unlock and args.unlock_only:
        print("Error: --skip-unlock and --unlock-only cannot be used together")
        sys.exit(1)
    
    db = SessionLocal()
    try:
        if args.unlock_only:
            # 仅执行追溯解锁
            result = await run_unlock_only(db)
            
            if result['success']:
                print("\n" + "=" * 80)
                print("✓ Retroactive unlock completed successfully!")
                print("=" * 80)
            else:
                print("\n" + "=" * 80)
                print("✗ Retroactive unlock failed")
                print("=" * 80)
                if result['errors']:
                    print("\nErrors:")
                    for error in result['errors'][:10]:
                        print(f"  - {error}")
                sys.exit(1)
        else:
            # 执行完整迁移
            result = await run_full_migration(db, skip_unlock=args.skip_unlock)
            
            print("\n" + "=" * 80)
            print("Migration Summary")
            print("=" * 80)
            print(f"End time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print()
            
            if result['success']:
                print("✓ All migration steps completed successfully!")
                print()
                
                if result['step1_progress']:
                    print(f"Step 1 (Progress field):")
                    print(f"  - Updated: {result['step1_progress']['updated_records']} records")
                
                if result['step2_achievements']:
                    print(f"Step 2 (New achievements):")
                    print(f"  - Added: {result['step2_achievements']['added_achievements']} achievements")
                
                if result['step3_unlock']:
                    print(f"Step 3 (Retroactive unlock):")
                    print(f"  - Unlocked: {result['step3_unlock']['total_unlocked']} achievements")
                    print(f"  - For: {len(result['step3_unlock']['details'])} users")
                
                if result['errors']:
                    print()
                    print(f"⚠ Note: {len(result['errors'])} non-critical errors occurred")
                
                print("\n" + "=" * 80)
            else:
                print("✗ Migration failed")
                print()
                if result['errors']:
                    print("Errors:")
                    for error in result['errors']:
                        print(f"  - {error}")
                print("\n" + "=" * 80)
                sys.exit(1)
    
    except Exception as e:
        print(f"\n✗ Migration failed with critical error: {e}")
        logger.error(f"Critical migration error: {e}", exc_info=True)
        sys.exit(1)
    
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(main())
