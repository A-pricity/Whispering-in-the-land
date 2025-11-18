"""
更新现有成就数据，修正触发条件格式和图标
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import Session
from database import SessionLocal
from models import Achievement
import uuid


def update_achievements():
    """更新成就数据"""
    db = SessionLocal()
    
    try:
        print("="*60)
        print("更新成就数据")
        print("="*60)
        
        # 删除所有现有成就
        print("\n删除现有成就数据...")
        deleted_count = db.query(Achievement).delete()
        db.commit()
        print(f"已删除 {deleted_count} 个成就")
        
        # 导入新的成就数据
        print("\n导入新的成就数据...")
        achievements_data = [
            # 学习类成就
            {
                "name": "初识诗词",
                "description": "完成第一首诗词的学习",
                "icon_url": "🎓",
                "trigger_condition": {"event_type": "poetry_added", "threshold": 1},
                "points": 10
            },
            {
                "name": "诗词爱好者",
                "description": "学习10首诗词",
                "icon_url": "📚",
                "trigger_condition": {"event_type": "poetry_added", "threshold": 10},
                "points": 50
            },
            {
                "name": "诗词达人",
                "description": "学习50首诗词",
                "icon_url": "🎯",
                "trigger_condition": {"event_type": "poetry_added", "threshold": 50},
                "points": 200
            },
            {
                "name": "诗词宗师",
                "description": "学习100首诗词",
                "icon_url": "👑",
                "trigger_condition": {"event_type": "poetry_added", "threshold": 100},
                "points": 500
            },
            
            # 测验类成就
            {
                "name": "初试锋芒",
                "description": "完成第一次测验",
                "icon_url": "⚔️",
                "trigger_condition": {"event_type": "quiz_completed", "threshold": 1},
                "points": 10
            },
            {
                "name": "勤学苦练",
                "description": "完成10次测验",
                "icon_url": "💪",
                "trigger_condition": {"event_type": "quiz_completed", "threshold": 10},
                "points": 50
            },
            {
                "name": "百战百胜",
                "description": "完成50次测验",
                "icon_url": "🏆",
                "trigger_condition": {"event_type": "quiz_completed", "threshold": 50},
                "points": 100
            },
            {
                "name": "满分达人",
                "description": "完成100次测验",
                "icon_url": "🌟",
                "trigger_condition": {"event_type": "quiz_completed", "threshold": 100},
                "points": 150
            },
            
            # 练习类成就
            {
                "name": "勤奋练习",
                "description": "生成100道练习题",
                "icon_url": "✍️",
                "trigger_condition": {"event_type": "exercise_generated", "threshold": 100},
                "points": 50
            },
            {
                "name": "题海战术",
                "description": "生成500道练习题",
                "icon_url": "📝",
                "trigger_condition": {"event_type": "exercise_generated", "threshold": 500},
                "points": 200
            },
            
            # 错题本类成就
            {
                "name": "知错能改",
                "description": "掌握10道错题",
                "icon_url": "✅",
                "trigger_condition": {"event_type": "wrong_question_mastered", "threshold": 10},
                "points": 30
            },
            {
                "name": "精益求精",
                "description": "掌握50道错题",
                "icon_url": "💯",
                "trigger_condition": {"event_type": "wrong_question_mastered", "threshold": 50},
                "points": 100
            },
            
            # 教学材料类成就
            {
                "name": "材料新手",
                "description": "生成第一份教学材料",
                "icon_url": "📄",
                "trigger_condition": {"event_type": "material_generated", "threshold": 1},
                "points": 10
            },
            {
                "name": "材料达人",
                "description": "生成10份教学材料",
                "icon_url": "📑",
                "trigger_condition": {"event_type": "material_generated", "threshold": 10},
                "points": 50
            },
            {
                "name": "教材编写者",
                "description": "生成50份教学材料",
                "icon_url": "📖",
                "trigger_condition": {"event_type": "material_generated", "threshold": 50},
                "points": 200
            },
            
            # 教师专属成就
            {
                "name": "教学新手",
                "description": "创建第一个班级",
                "icon_url": "🏫",
                "trigger_condition": {"event_type": "class_created", "threshold": 1},
                "points": 20
            },
            {
                "name": "班级管理者",
                "description": "创建3个班级",
                "icon_url": "👨‍🏫",
                "trigger_condition": {"event_type": "class_created", "threshold": 3},
                "points": 50
            },
            {
                "name": "桃李满园",
                "description": "创建5个班级",
                "icon_url": "🌸",
                "trigger_condition": {"event_type": "class_created", "threshold": 5},
                "points": 100
            },
            
            # 学生专属成就
            {
                "name": "加入学习",
                "description": "加入第一个班级",
                "icon_url": "🎒",
                "trigger_condition": {"event_type": "class_joined", "threshold": 1},
                "points": 10
            },
            
            # 大纲上传成就
            {
                "name": "大纲上传者",
                "description": "上传第一份教学大纲",
                "icon_url": "📋",
                "trigger_condition": {"event_type": "syllabus_uploaded", "threshold": 1},
                "points": 20
            },
            {
                "name": "大纲专家",
                "description": "上传5份教学大纲",
                "icon_url": "📊",
                "trigger_condition": {"event_type": "syllabus_uploaded", "threshold": 5},
                "points": 80
            },
        ]
        
        imported_count = 0
        for achievement_data in achievements_data:
            achievement = Achievement(
                id=uuid.uuid4(),
                name=achievement_data["name"],
                description=achievement_data["description"],
                icon_url=achievement_data["icon_url"],
                trigger_condition=achievement_data["trigger_condition"],
                points=achievement_data["points"]
            )
            db.add(achievement)
            imported_count += 1
            event_type = achievement_data["trigger_condition"]["event_type"]
            threshold = achievement_data["trigger_condition"]["threshold"]
            print(f"  ✓ 导入: {achievement_data['name']} ({achievement_data['points']}积分)")
            print(f"    触发条件: {event_type} - 次数: {threshold}")
        
        db.commit()
        
        print("\n" + "="*60)
        print(f"更新完成！共导入 {imported_count} 个成就")
        print("="*60)
        
    except Exception as e:
        db.rollback()
        print(f"\n更新失败：{e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    print("="*60)
    print("成就数据更新工具")
    print("将删除现有成就并导入新的成就数据")
    print("="*60)
    print()
    
    confirm = input("确认要继续吗？(yes/no): ")
    if confirm.lower() == 'yes':
        update_achievements()
    else:
        print("操作已取消")
