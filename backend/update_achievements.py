"""
更新成就定义脚本
用于添加新的成就定义到数据库
"""
from sqlalchemy.orm import Session
from database import SessionLocal, engine, Base
from models import Achievement
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def update_achievements(db: Session):
    """更新成就定义，添加新的成就"""
    
    # 新增的成就定义
    new_achievements = [
        # 课程设计相关成就
        {
            "name": "课程设计新手",
            "description": "创建第一个课程设计",
            "icon_url": None,
            "trigger_condition": {
                "event_type": "material_generated",
                "threshold": 1
            },
            "points": 10
        },
        {
            "name": "课程设计师",
            "description": "创建10个课程设计",
            "icon_url": None,
            "trigger_condition": {
                "event_type": "material_generated",
                "threshold": 10
            },
            "points": 50
        },
        {
            "name": "课程设计大师",
            "description": "创建50个课程设计",
            "icon_url": None,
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
            "icon_url": None,
            "trigger_condition": {
                "event_type": "image_generated",
                "threshold": 1
            },
            "points": 10
        },
        {
            "name": "艺术创作者",
            "description": "生成10张诗词意境图像",
            "icon_url": None,
            "trigger_condition": {
                "event_type": "image_generated",
                "threshold": 10
            },
            "points": 50
        },
        {
            "name": "意境大师",
            "description": "生成50张诗词意境图像",
            "icon_url": None,
            "trigger_condition": {
                "event_type": "image_generated",
                "threshold": 50
            },
            "points": 150
        },
        {
            "name": "艺术宗师",
            "description": "生成200张诗词意境图像",
            "icon_url": None,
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
            "icon_url": None,
            "trigger_condition": {
                "event_type": "quiz_created",
                "threshold": 1
            },
            "points": 10
        },
        {
            "name": "出题达人",
            "description": "创建10个测验",
            "icon_url": None,
            "trigger_condition": {
                "event_type": "quiz_created",
                "threshold": 10
            },
            "points": 50
        },
        {
            "name": "出题专家",
            "description": "创建50个测验",
            "icon_url": None,
            "trigger_condition": {
                "event_type": "quiz_created",
                "threshold": 50
            },
            "points": 150
        },
        {
            "name": "出题大师",
            "description": "创建100个测验",
            "icon_url": None,
            "trigger_condition": {
                "event_type": "quiz_created",
                "threshold": 100
            },
            "points": 300
        }
    ]
    
    created_count = 0
    updated_count = 0
    
    for achievement_data in new_achievements:
        # 检查是否已存在
        existing = db.query(Achievement).filter(
            Achievement.name == achievement_data["name"]
        ).first()
        
        if not existing:
            # 创建新成就
            achievement = Achievement(**achievement_data)
            db.add(achievement)
            created_count += 1
            logger.info(f"Created new achievement: {achievement_data['name']}")
        else:
            # 更新现有成就（如果需要）
            existing.description = achievement_data["description"]
            existing.trigger_condition = achievement_data["trigger_condition"]
            existing.points = achievement_data["points"]
            if achievement_data.get("icon_url"):
                existing.icon_url = achievement_data["icon_url"]
            updated_count += 1
            logger.info(f"Updated existing achievement: {achievement_data['name']}")
    
    db.commit()
    logger.info(f"Created {created_count} new achievements, updated {updated_count} existing achievements")
    return created_count, updated_count


if __name__ == "__main__":
    # 确保数据库表存在
    Base.metadata.create_all(bind=engine)
    
    # 更新成就
    db = SessionLocal()
    try:
        created, updated = update_achievements(db)
        print(f"✓ Successfully created {created} new achievements and updated {updated} existing achievements")
    except Exception as e:
        logger.error(f"Failed to update achievements: {e}")
        print(f"✗ Failed to update achievements: {e}")
        db.rollback()
    finally:
        db.close()
