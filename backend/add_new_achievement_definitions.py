"""
数据库迁移脚本：添加新的成就定义

此脚本用于向数据库添加新的成就定义，包括：
- 课程设计相关成就
- 诗词意境图像相关成就
- 测验创建相关成就

这些成就已经在 init_achievements.py 中定义，此脚本确保它们被添加到数据库中。

运行方式：
    python add_new_achievement_definitions.py
"""
from sqlalchemy.orm import Session
from database import SessionLocal, engine
from models import Achievement
import logging
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# 新增成就定义
NEW_ACHIEVEMENTS = [
    # 课程设计相关成就
    {
        "name": "课程设计新手",
        "description": "创建第一个课程设计",
        "icon_url": "✏️",
        "trigger_condition": {
            "event_type": "material_generated",
            "threshold": 1
        },
        "points": 10
    },
    {
        "name": "课程设计师",
        "description": "创建10个课程设计",
        "icon_url": "📐",
        "trigger_condition": {
            "event_type": "material_generated",
            "threshold": 10
        },
        "points": 50
    },
    {
        "name": "课程设计大师",
        "description": "创建50个课程设计",
        "icon_url": "🎨",
        "trigger_condition": {
            "event_type": "material_generated",
            "threshold": 50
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


def add_new_achievements(db: Session) -> dict:
    """
    添加新的成就定义到数据库
    
    Returns:
        {
            'total_achievements': int,
            'added_achievements': int,
            'existing_achievements': int,
            'added_names': List[str],
            'errors': List[str]
        }
    """
    logger.info("Starting to add new achievement definitions")
    
    try:
        total_achievements = len(NEW_ACHIEVEMENTS)
        added_achievements = 0
        existing_achievements = 0
        added_names = []
        errors = []
        
        for achievement_data in NEW_ACHIEVEMENTS:
            try:
                # 检查是否已存在
                existing = db.query(Achievement).filter(
                    Achievement.name == achievement_data["name"]
                ).first()
                
                if existing:
                    existing_achievements += 1
                    logger.info(f"Achievement already exists: {achievement_data['name']}")
                else:
                    # 创建新成就
                    achievement = Achievement(**achievement_data)
                    db.add(achievement)
                    added_achievements += 1
                    added_names.append(achievement_data['name'])
                    logger.info(f"Added new achievement: {achievement_data['name']}")
            
            except Exception as e:
                error_msg = f"Error adding achievement '{achievement_data['name']}': {str(e)}"
                logger.error(error_msg, exc_info=True)
                errors.append(error_msg)
                continue
        
        # 提交所有更改
        if added_achievements > 0:
            db.commit()
            logger.info(f"Committed {added_achievements} new achievements to database")
        
        result = {
            'total_achievements': total_achievements,
            'added_achievements': added_achievements,
            'existing_achievements': existing_achievements,
            'added_names': added_names,
            'errors': errors
        }
        
        logger.info(
            f"Achievement addition completed: "
            f"{added_achievements} added, "
            f"{existing_achievements} already existed, "
            f"{len(errors)} errors"
        )
        
        return result
    
    except Exception as e:
        logger.error(f"Critical error during achievement addition: {e}", exc_info=True)
        db.rollback()
        raise


def verify_achievements(db: Session) -> dict:
    """
    验证新成就是否已添加
    
    Returns:
        {
            'total_in_db': int,
            'new_achievements_found': int,
            'missing_achievements': List[str]
        }
    """
    logger.info("Verifying new achievements in database")
    
    # 获取数据库中的所有成就
    all_achievements = db.query(Achievement).all()
    total_in_db = len(all_achievements)
    
    # 检查新成就是否存在
    new_achievements_found = 0
    missing_achievements = []
    
    for achievement_data in NEW_ACHIEVEMENTS:
        existing = db.query(Achievement).filter(
            Achievement.name == achievement_data["name"]
        ).first()
        
        if existing:
            new_achievements_found += 1
            logger.debug(f"Verified: {achievement_data['name']} exists in database")
        else:
            missing_achievements.append(achievement_data['name'])
            logger.warning(f"Missing: {achievement_data['name']} not found in database")
    
    result = {
        'total_in_db': total_in_db,
        'new_achievements_found': new_achievements_found,
        'missing_achievements': missing_achievements
    }
    
    logger.info(f"Verification results: {result}")
    
    return result


def list_all_achievements(db: Session):
    """列出数据库中的所有成就"""
    logger.info("Listing all achievements in database")
    
    achievements = db.query(Achievement).order_by(Achievement.created_at).all()
    
    print("\nAll achievements in database:")
    print("-" * 80)
    
    # 按事件类型分组
    by_event_type = {}
    for achievement in achievements:
        event_type = achievement.trigger_condition.get('event_type', 'unknown')
        if event_type not in by_event_type:
            by_event_type[event_type] = []
        by_event_type[event_type].append(achievement)
    
    for event_type, achs in sorted(by_event_type.items()):
        print(f"\n{event_type.upper()}:")
        for ach in achs:
            threshold = ach.trigger_condition.get('threshold', 'N/A')
            print(f"  - {ach.name} ({ach.points} points, threshold: {threshold})")
    
    print("-" * 80)
    print(f"Total: {len(achievements)} achievements")


if __name__ == "__main__":
    print("=" * 80)
    print("Add New Achievement Definitions")
    print("=" * 80)
    print()
    
    db = SessionLocal()
    try:
        # 添加新成就
        print("Step 1: Adding new achievement definitions...")
        addition_result = add_new_achievements(db)
        
        print(f"\n✓ Addition completed:")
        print(f"  - Total to add: {addition_result['total_achievements']}")
        print(f"  - Added: {addition_result['added_achievements']}")
        print(f"  - Already existed: {addition_result['existing_achievements']}")
        
        if addition_result['added_names']:
            print(f"\n  Added achievements:")
            for name in addition_result['added_names']:
                print(f"    - {name}")
        
        if addition_result['errors']:
            print(f"\n  Errors: {len(addition_result['errors'])}")
            for error in addition_result['errors']:
                print(f"    - {error}")
        
        # 验证结果
        print("\nStep 2: Verifying new achievements...")
        verification_result = verify_achievements(db)
        
        print(f"\n✓ Verification completed:")
        print(f"  - Total achievements in DB: {verification_result['total_in_db']}")
        print(f"  - New achievements found: {verification_result['new_achievements_found']}/{len(NEW_ACHIEVEMENTS)}")
        
        if verification_result['missing_achievements']:
            print(f"\n⚠ Warning: Missing achievements:")
            for name in verification_result['missing_achievements']:
                print(f"    - {name}")
        else:
            print(f"\n✓ All new achievements successfully added to database")
        
        # 列出所有成就
        print("\nStep 3: Listing all achievements...")
        list_all_achievements(db)
        
        print("\n" + "=" * 80)
        print("Achievement addition completed successfully!")
        print("=" * 80)
    
    except Exception as e:
        print(f"\n✗ Achievement addition failed: {e}")
        logger.error(f"Achievement addition failed: {e}", exc_info=True)
    
    finally:
        db.close()
