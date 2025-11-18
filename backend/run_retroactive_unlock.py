"""
追溯解锁执行脚本

此脚本用于执行追溯解锁操作，为已满足条件但未解锁的成就进行补发。

支持三种模式：
1. 为所有用户追溯解锁所有成就
2. 为特定用户追溯解锁所有成就
3. 为所有用户追溯解锁特定成就

运行方式：
    # 为所有用户追溯解锁
    python run_retroactive_unlock.py --all
    
    # 为特定用户追溯解锁
    python run_retroactive_unlock.py --user <user_id>
    
    # 为所有用户解锁特定成就
    python run_retroactive_unlock.py --achievement <achievement_id>
    
    # 为所有用户解锁特定成就（按名称）
    python run_retroactive_unlock.py --achievement-name "意境画师"
"""
import asyncio
import argparse
import sys
from sqlalchemy.orm import Session
from database import SessionLocal
from retroactive_unlock_service import RetroactiveUnlockService
from models import Achievement, User
from uuid import UUID
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def unlock_all_users(db: Session) -> dict:
    """为所有用户追溯解锁"""
    logger.info("Starting retroactive unlock for all users")
    print("\n" + "=" * 80)
    print("Retroactive Unlock - All Users")
    print("=" * 80)
    print()
    
    service = RetroactiveUnlockService(db)
    result = await service.unlock_all_users()
    
    return result


async def unlock_for_user(db: Session, user_id: str) -> dict:
    """为特定用户追溯解锁"""
    logger.info(f"Starting retroactive unlock for user {user_id}")
    print("\n" + "=" * 80)
    print(f"Retroactive Unlock - User {user_id}")
    print("=" * 80)
    print()
    
    try:
        user_uuid = UUID(user_id)
    except ValueError:
        raise ValueError(f"Invalid user ID format: {user_id}")
    
    # 验证用户是否存在
    user = db.query(User).filter(User.id == user_uuid).first()
    if not user:
        raise ValueError(f"User not found: {user_id}")
    
    print(f"User: {user.username} ({user.email})")
    print()
    
    service = RetroactiveUnlockService(db)
    result = await service.unlock_for_user(user_uuid)
    
    return result


async def unlock_specific_achievement(db: Session, achievement_id: str) -> dict:
    """为所有用户解锁特定成就"""
    logger.info(f"Starting retroactive unlock for achievement {achievement_id}")
    print("\n" + "=" * 80)
    print(f"Retroactive Unlock - Achievement {achievement_id}")
    print("=" * 80)
    print()
    
    try:
        achievement_uuid = UUID(achievement_id)
    except ValueError:
        raise ValueError(f"Invalid achievement ID format: {achievement_id}")
    
    # 验证成就是否存在
    achievement = db.query(Achievement).filter(Achievement.id == achievement_uuid).first()
    if not achievement:
        raise ValueError(f"Achievement not found: {achievement_id}")
    
    print(f"Achievement: {achievement.name}")
    print(f"Description: {achievement.description}")
    print(f"Points: {achievement.points}")
    print()
    
    service = RetroactiveUnlockService(db)
    result = await service.unlock_specific_achievement(achievement_uuid)
    
    return result


async def unlock_achievement_by_name(db: Session, achievement_name: str) -> dict:
    """通过名称为所有用户解锁特定成就"""
    logger.info(f"Starting retroactive unlock for achievement '{achievement_name}'")
    print("\n" + "=" * 80)
    print(f"Retroactive Unlock - Achievement '{achievement_name}'")
    print("=" * 80)
    print()
    
    # 查找成就
    achievement = db.query(Achievement).filter(Achievement.name == achievement_name).first()
    if not achievement:
        raise ValueError(f"Achievement not found: {achievement_name}")
    
    print(f"Achievement ID: {achievement.id}")
    print(f"Description: {achievement.description}")
    print(f"Points: {achievement.points}")
    print()
    
    service = RetroactiveUnlockService(db)
    result = await service.unlock_specific_achievement(achievement.id)
    
    return result


def print_all_users_result(result: dict):
    """打印所有用户追溯解锁结果"""
    print("✓ Retroactive unlock completed for all users")
    print()
    print(f"Summary:")
    print(f"  - Total users: {result['total_users']}")
    print(f"  - Processed users: {result['processed_users']}")
    print(f"  - Failed users: {result['failed_users']}")
    print(f"  - Total achievements unlocked: {result['total_unlocked']}")
    print()
    
    if result['details']:
        print(f"Users with unlocked achievements ({len(result['details'])}):")
        for detail in result['details'][:20]:  # 只显示前20个
            print(f"  - {detail['username']}: {detail['unlocked_count']} achievements")
            if detail['unlocked_achievements']:
                for ach_name in detail['unlocked_achievements'][:5]:  # 每个用户最多显示5个
                    print(f"      • {ach_name}")
                if len(detail['unlocked_achievements']) > 5:
                    print(f"      ... and {len(detail['unlocked_achievements']) - 5} more")
        
        if len(result['details']) > 20:
            print(f"  ... and {len(result['details']) - 20} more users")
    
    if result['errors']:
        print()
        print(f"⚠ Errors occurred ({len(result['errors'])}):")
        for error in result['errors'][:10]:  # 只显示前10个错误
            print(f"  - User {error.get('username', 'unknown')}: {error.get('error', 'Unknown error')}")
        if len(result['errors']) > 10:
            print(f"  ... and {len(result['errors']) - 10} more errors")


def print_single_user_result(result: dict):
    """打印单个用户追溯解锁结果"""
    print("✓ Retroactive unlock completed for user")
    print()
    print(f"Summary:")
    print(f"  - Achievements checked: {result['checked_count']}")
    print(f"  - Achievements unlocked: {result['unlocked_count']}")
    print()
    
    if result['unlocked_achievements']:
        print(f"Unlocked achievements:")
        for ach_name in result['unlocked_achievements']:
            print(f"  - {ach_name}")
    else:
        print("No new achievements unlocked.")
    
    if result['errors']:
        print()
        print(f"⚠ Errors occurred ({len(result['errors'])}):")
        for error in result['errors']:
            print(f"  - {error}")


def print_achievement_result(result: dict):
    """打印特定成就追溯解锁结果"""
    print("✓ Retroactive unlock completed for achievement")
    print()
    print(f"Summary:")
    print(f"  - Achievement: {result['achievement_name']}")
    print(f"  - Total users checked: {result['total_users']}")
    print(f"  - Users unlocked: {result['unlocked_count']}")
    print(f"  - Failed: {result['failed_count']}")
    print()
    
    if result['user_ids']:
        print(f"Users who unlocked this achievement ({len(result['user_ids'])}):")
        for user_id in result['user_ids'][:20]:  # 只显示前20个
            print(f"  - {user_id}")
        if len(result['user_ids']) > 20:
            print(f"  ... and {len(result['user_ids']) - 20} more users")
    else:
        print("No users unlocked this achievement.")
    
    if result['errors']:
        print()
        print(f"⚠ Errors occurred ({len(result['errors'])}):")
        for error in result['errors'][:10]:  # 只显示前10个错误
            print(f"  - User {error.get('username', 'unknown')}: {error.get('error', 'Unknown error')}")
        if len(result['errors']) > 10:
            print(f"  ... and {len(result['errors']) - 10} more errors")


def list_achievements(db: Session):
    """列出所有成就"""
    achievements = db.query(Achievement).order_by(Achievement.name).all()
    
    print("\n" + "=" * 80)
    print("Available Achievements")
    print("=" * 80)
    print()
    
    for ach in achievements:
        event_type = ach.trigger_condition.get('event_type', 'unknown')
        threshold = ach.trigger_condition.get('threshold', 'N/A')
        print(f"ID: {ach.id}")
        print(f"Name: {ach.name}")
        print(f"Description: {ach.description}")
        print(f"Event Type: {event_type}, Threshold: {threshold}")
        print(f"Points: {ach.points}")
        print("-" * 80)


def list_users(db: Session):
    """列出所有用户"""
    users = db.query(User).order_by(User.username).all()
    
    print("\n" + "=" * 80)
    print("Available Users")
    print("=" * 80)
    print()
    
    for user in users:
        print(f"ID: {user.id}")
        print(f"Username: {user.username}")
        print(f"Email: {user.email}")
        print(f"Role: {user.role.value}")
        print("-" * 80)


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='Execute retroactive unlock for achievements',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Unlock all achievements for all users
  python run_retroactive_unlock.py --all
  
  # Unlock all achievements for a specific user
  python run_retroactive_unlock.py --user <user_id>
  
  # Unlock a specific achievement for all users (by ID)
  python run_retroactive_unlock.py --achievement <achievement_id>
  
  # Unlock a specific achievement for all users (by name)
  python run_retroactive_unlock.py --achievement-name "意境画师"
  
  # List all achievements
  python run_retroactive_unlock.py --list-achievements
  
  # List all users
  python run_retroactive_unlock.py --list-users
        """
    )
    
    parser.add_argument('--all', action='store_true',
                        help='Unlock all achievements for all users')
    parser.add_argument('--user', type=str,
                        help='Unlock all achievements for a specific user (user ID)')
    parser.add_argument('--achievement', type=str,
                        help='Unlock a specific achievement for all users (achievement ID)')
    parser.add_argument('--achievement-name', type=str,
                        help='Unlock a specific achievement for all users (achievement name)')
    parser.add_argument('--list-achievements', action='store_true',
                        help='List all available achievements')
    parser.add_argument('--list-users', action='store_true',
                        help='List all users')
    
    args = parser.parse_args()
    
    # 检查是否提供了参数
    if not any([args.all, args.user, args.achievement, args.achievement_name, 
                args.list_achievements, args.list_users]):
        parser.print_help()
        sys.exit(1)
    
    db = SessionLocal()
    try:
        # 列出成就
        if args.list_achievements:
            list_achievements(db)
            return
        
        # 列出用户
        if args.list_users:
            list_users(db)
            return
        
        # 执行追溯解锁
        if args.all:
            result = await unlock_all_users(db)
            print_all_users_result(result)
        
        elif args.user:
            result = await unlock_for_user(db, args.user)
            print_single_user_result(result)
        
        elif args.achievement:
            result = await unlock_specific_achievement(db, args.achievement)
            print_achievement_result(result)
        
        elif args.achievement_name:
            result = await unlock_achievement_by_name(db, args.achievement_name)
            print_achievement_result(result)
        
        print("\n" + "=" * 80)
        print("Retroactive unlock completed successfully!")
        print("=" * 80)
    
    except ValueError as e:
        print(f"\n✗ Error: {e}")
        logger.error(f"Validation error: {e}")
        sys.exit(1)
    
    except Exception as e:
        print(f"\n✗ Retroactive unlock failed: {e}")
        logger.error(f"Retroactive unlock failed: {e}", exc_info=True)
        sys.exit(1)
    
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(main())
