"""
验证新成就定义脚本
用于检查新成就是否已正确添加到数据库
"""
from sqlalchemy.orm import Session
from database import SessionLocal
from models import Achievement
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def verify_new_achievements(db: Session):
    """验证新成就是否已添加"""
    
    # 新增的成就名称列表
    new_achievement_names = [
        # 课程设计相关
        "课程设计新手",
        "课程设计师",
        "课程设计大师",
        # 诗词意境图像相关
        "意境画师",
        "艺术创作者",
        "意境大师",
        "艺术宗师",
        # 测验创建相关
        "出题新手",
        "出题达人",
        "出题专家",
        "出题大师"
    ]
    
    print("\n" + "="*60)
    print("验证新成就定义")
    print("="*60 + "\n")
    
    found_count = 0
    missing_count = 0
    
    for name in new_achievement_names:
        achievement = db.query(Achievement).filter(
            Achievement.name == name
        ).first()
        
        if achievement:
            found_count += 1
            print(f"✓ {name}")
            print(f"  描述: {achievement.description}")
            print(f"  积分: {achievement.points}")
            print(f"  事件类型: {achievement.trigger_condition.get('event_type')}")
            print(f"  阈值: {achievement.trigger_condition.get('threshold')}")
            print()
        else:
            missing_count += 1
            print(f"✗ {name} - 未找到")
            print()
    
    # 统计信息
    print("="*60)
    print(f"总计: {len(new_achievement_names)} 个新成就")
    print(f"已找到: {found_count} 个")
    print(f"缺失: {missing_count} 个")
    print("="*60 + "\n")
    
    # 显示所有成就统计
    total_achievements = db.query(Achievement).count()
    print(f"数据库中总成就数: {total_achievements}")
    
    # 按事件类型分组统计
    print("\n按事件类型分组:")
    event_types = [
        "quiz_completed",
        "quiz_created",
        "material_generated",
        "exercise_generated",
        "poetry_added",
        "image_generated",
        "high_score",
        "perfect_score"
    ]
    
    for event_type in event_types:
        from sqlalchemy import cast, String
        count = db.query(Achievement).filter(
            cast(Achievement.trigger_condition['event_type'], String) == event_type
        ).count()
        print(f"  {event_type}: {count} 个成就")
    
    return found_count == len(new_achievement_names)


if __name__ == "__main__":
    db = SessionLocal()
    try:
        success = verify_new_achievements(db)
        
        if success:
            print("\n✓ 所有新成就已成功添加！")
            exit(0)
        else:
            print("\n✗ 部分成就缺失，请运行 update_achievements.py")
            exit(1)
    except Exception as e:
        logger.error(f"验证失败: {e}")
        print(f"\n✗ 验证过程出错: {e}")
        exit(1)
    finally:
        db.close()
