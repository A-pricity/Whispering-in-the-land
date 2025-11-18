"""
添加新的成就定义到数据库

此脚本添加课程设计、诗词意境图像和测验创建相关的新成就
"""
from sqlalchemy.orm import Session
from database import SessionLocal, engine
from models import Achievement
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def add_new_achievements(db: Session):
    """
    添加新的成就定义
    
    包括：
    - 课程设计相关成就
    - 诗词意境图像相关成就
    - 测验创建相关成就
    """
    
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
    
    created_count = 0
    skipped_count = 0
    
    for achievement_data in new_achievements:
        # 检查是否已存在
        existing = db.query(Achievement).filter(
            Achievement.name == achievement_data["name"]
        ).first()
        
        if not existing:
            achievement = Achievement(**achievement_data)
            db.add(achievement)
            created_count += 1
            logger.info(f"Created achievement: {achievement_data['name']}")
        else:
            skipped_count += 1
            logger.info(f"Achievement already exists: {achievement_data['name']}")
    
    db.commit()
    logger.info(f"Created {created_count} new achievements, skipped {skipped_count} existing")
    
    return {
        "created": created_count,
        "skipped": skipped_count,
        "total": len(new_achievements)
    }


def list_all_achievements(db: Session):
    """列出所有成就"""
    achievements = db.query(Achievement).order_by(Achievement.created_at).all()
    
    print("\nAll Achievements:")
    print("-" * 80)
    for i, achievement in enumerate(achievements, 1):
        event_type = achievement.trigger_condition.get("event_type", "unknown")
        threshold = achievement.trigger_condition.get("threshold", "N/A")
        print(f"{i}. {achievement.name}")
        print(f"   Description: {achievement.description}")
        print(f"   Event: {event_type}, Threshold: {threshold}, Points: {achievement.points}")
        print()
    
    return len(achievements)


if __name__ == "__main__":
    db = SessionLocal()
    try:
        print("=" * 80)
        print("Add New Achievements Script")
        print("=" * 80)
        print()
        
        # 添加新成就
        print("Adding new achievements...")
        result = add_new_achievements(db)
        print(f"✓ Created {result['created']} new achievements")
        print(f"  Skipped {result['skipped']} existing achievements")
        print(f"  Total processed: {result['total']}")
        print()
        
        # 列出所有成就
        total = list_all_achievements(db)
        print("-" * 80)
        print(f"Total achievements in database: {total}")
        print()
        
        print("=" * 80)
        print("Script completed successfully")
        print("=" * 80)
        
    except Exception as e:
        logger.error(f"Failed to add achievements: {e}")
        print(f"✗ Failed to add achievements: {e}")
    finally:
        db.close()
