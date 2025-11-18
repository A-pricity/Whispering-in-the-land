"""
初始化默认成就
"""
from sqlalchemy.orm import Session
from database import SessionLocal, engine, Base
from models import Achievement
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def init_default_achievements(db: Session):
    """初始化默认成就"""
    
    default_achievements = [
        {
            "name": "初出茅庐",
            "description": "完成第一次测验",
            "icon_url": "🎯",
            "trigger_condition": {
                "event_type": "quiz_completed",
                "threshold": 1
            },
            "points": 10
        },
        {
            "name": "勤学苦练",
            "description": "完成10次测验",
            "icon_url": "📚",
            "trigger_condition": {
                "event_type": "quiz_completed",
                "threshold": 10
            },
            "points": 50
        },
        {
            "name": "百炼成钢",
            "description": "完成100次测验",
            "icon_url": "💪",
            "trigger_condition": {
                "event_type": "quiz_completed",
                "threshold": 100
            },
            "points": 200
        },
        {
            "name": "优秀学子",
            "description": "获得一次90分以上的成绩",
            "icon_url": "⭐",
            "trigger_condition": {
                "event_type": "high_score",
                "target_value": 90
            },
            "points": 30
        },
        {
            "name": "满分达人",
            "description": "获得一次满分",
            "icon_url": "💯",
            "trigger_condition": {
                "event_type": "perfect_score",
                "threshold": 1
            },
            "points": 50
        },
        {
            "name": "完美主义者",
            "description": "获得10次满分",
            "icon_url": "👑",
            "trigger_condition": {
                "event_type": "perfect_score",
                "threshold": 10
            },
            "points": 200
        },
        {
            "name": "教学新手",
            "description": "生成第一份教学材料",
            "icon_url": "🌱",
            "trigger_condition": {
                "event_type": "material_generated",
                "threshold": 1
            },
            "points": 10
        },
        {
            "name": "备课达人",
            "description": "生成50份教学材料",
            "icon_url": "📖",
            "trigger_condition": {
                "event_type": "material_generated",
                "threshold": 50
            },
            "points": 100
        },
        {
            "name": "资深教师",
            "description": "生成200份教学材料",
            "icon_url": "🎓",
            "trigger_condition": {
                "event_type": "material_generated",
                "threshold": 200
            },
            "points": 300
        },
        {
            "name": "题库建设者",
            "description": "生成100道练习题",
            "icon_url": "🔨",
            "trigger_condition": {
                "event_type": "exercise_generated",
                "threshold": 100
            },
            "points": 100
        },
        {
            "name": "题库大师",
            "description": "生成500道练习题",
            "icon_url": "🏆",
            "trigger_condition": {
                "event_type": "exercise_generated",
                "threshold": 500
            },
            "points": 300
        },
        {
            "name": "诗词收藏家",
            "description": "添加10首诗词到个人诗词库",
            "icon_url": "📜",
            "trigger_condition": {
                "event_type": "poetry_added",
                "threshold": 10
            },
            "points": 50
        },
        {
            "name": "诗词博学者",
            "description": "添加50首诗词到个人诗词库",
            "icon_url": "📝",
            "trigger_condition": {
                "event_type": "poetry_added",
                "threshold": 50
            },
            "points": 150
        },
        {
            "name": "诗词大师",
            "description": "添加200首诗词到个人诗词库",
            "icon_url": "🎭",
            "trigger_condition": {
                "event_type": "poetry_added",
                "threshold": 200
            },
            "points": 500
        },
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
    
    created_count = 0
    for achievement_data in default_achievements:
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
            logger.info(f"Achievement already exists: {achievement_data['name']}")
    
    db.commit()
    logger.info(f"Initialized {created_count} new achievements")
    return created_count


if __name__ == "__main__":
    # 创建数据库表
    Base.metadata.create_all(bind=engine)
    
    # 初始化成就
    db = SessionLocal()
    try:
        count = init_default_achievements(db)
        print(f"✓ Successfully initialized {count} achievements")
    except Exception as e:
        logger.error(f"Failed to initialize achievements: {e}")
        print(f"✗ Failed to initialize achievements: {e}")
    finally:
        db.close()
