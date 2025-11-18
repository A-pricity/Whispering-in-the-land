"""
批量导入基础数据：学段、教材版本、成就
使用管理员账号导入
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import Session
from database import SessionLocal
from models import (
    User, UserRole, GradeLevel, 
    Achievement, TextbookVersion, GradeLevelData
)
import uuid


def get_grade_level_data():
    """学段基础数据"""
    return [
        {"name": "primary", "display_name": "小学", "order": 1},
        {"name": "middle", "display_name": "初中", "order": 2},
        {"name": "high", "display_name": "高中", "order": 3},
    ]


def get_textbook_versions():
    """教材版本数据"""
    return [
        {
            "name": "PEP",
            "display_name": "人教版（部编版）",
            "publisher": "人民教育出版社"
        },
        {
            "name": "BNU",
            "display_name": "北师大版",
            "publisher": "北京师范大学出版社"
        },
        {
            "name": "HNUP",
            "display_name": "湘教版",
            "publisher": "湖南教育出版社"
        },
        {
            "name": "SUEP",
            "display_name": "苏教版",
            "publisher": "江苏教育出版社"
        },
        {
            "name": "HEP",
            "display_name": "冀教版",
            "publisher": "河北教育出版社"
        },
        {
            "name": "SDEP",
            "display_name": "鲁教版",
            "publisher": "山东教育出版社"
        },
        {
            "name": "ESP",
            "display_name": "教科版",
            "publisher": "教育科学出版社"
        },
        {
            "name": "FLTRP",
            "display_name": "外研版（新标准）",
            "publisher": "外语教学与研究出版社"
        },
        {
            "name": "YLP",
            "display_name": "译林版",
            "publisher": "译林出版社"
        },
        {
            "name": "SEP-Oxford",
            "display_name": "沪教版（牛津上海版）",
            "publisher": "上海教育出版社（与牛津大学出版社合作）"
        },
        {
            "name": "RAEP",
            "display_name": "仁爱版",
            "publisher": "北京市仁爱教育研究所（北京联合出版集团）"
        },
        {
            "name": "ZJEP",
            "display_name": "浙教版",
            "publisher": "浙江教育出版社"
        },
        {
            "name": "GDEP",
            "display_name": "粤教版",
            "publisher": "广东教育出版社"
        },
        {
            "name": "BPH",
            "display_name": "北京版",
            "publisher": "北京出版社"
        },
        {
            "name": "SNUP",
            "display_name": "西师大版",
            "publisher": "陕西师范大学出版社"
        },
        {
            "name": "S-Edition",
            "display_name": "语文S版",
            "publisher": "语文出版社"
        },
        {
            "name": "CCTP",
            "display_name": "长春版",
            "publisher": "长春出版社"
        },
        {
            "name": "HBEP",
            "display_name": "鄂教版",
            "publisher": "湖北教育出版社"
        },
    ]


def get_achievements():
    """成就数据 - 使用前端期望的格式 {event_type, threshold}"""
    return [
        # 学习类成就
        {
            "name": "初识诗词",
            "description": "完成第一首诗词的学习",
            "icon_url": "🎓",  # 使用emoji作为默认图标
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


def import_basic_data(admin_username: str = "admin"):
    """
    导入基础数据
    
    Args:
        admin_username: 管理员用户名，默认为 "admin"
    """
    db = SessionLocal()
    
    try:
        # 查找管理员用户
        admin_user = db.query(User).filter(
            User.username == admin_username,
            User.role == UserRole.ADMIN
        ).first()
        
        if not admin_user:
            print(f"错误：未找到管理员用户 '{admin_username}'")
            print("请先创建管理员账号")
            return
        
        print(f"使用管理员账号：{admin_user.username} (ID: {admin_user.id})")
        print("\n" + "="*60)
        
        # 1. 导入学段数据
        print("\n【1/3】导入学段数据...")
        grade_levels = get_grade_level_data()
        imported_grades = 0
        skipped_grades = 0
        
        for grade_data in grade_levels:
            existing = db.query(GradeLevelData).filter(
                GradeLevelData.name == grade_data["name"]
            ).first()
            
            if existing:
                print(f"  ⊘ 跳过（已存在）: {grade_data['display_name']}")
                skipped_grades += 1
                continue
            
            grade_level = GradeLevelData(
                id=uuid.uuid4(),
                name=grade_data["name"],
                display_name=grade_data["display_name"],
                order=grade_data["order"]
            )
            db.add(grade_level)
            imported_grades += 1
            print(f"  ✓ 导入: {grade_data['display_name']} ({grade_data['name']})")
        
        db.commit()
        print(f"\n学段数据导入完成: 成功 {imported_grades} 个，跳过 {skipped_grades} 个")
        
        # 2. 导入教材版本数据
        print("\n" + "="*60)
        print("\n【2/3】导入教材版本数据...")
        textbook_versions = get_textbook_versions()
        imported_versions = 0
        skipped_versions = 0
        
        for version_data in textbook_versions:
            existing = db.query(TextbookVersion).filter(
                TextbookVersion.name == version_data["name"]
            ).first()
            
            if existing:
                print(f"  ⊘ 跳过（已存在）: {version_data['display_name']}")
                skipped_versions += 1
                continue
            
            textbook_version = TextbookVersion(
                id=uuid.uuid4(),
                name=version_data["name"],
                display_name=version_data["display_name"],
                publisher=version_data["publisher"]
            )
            db.add(textbook_version)
            imported_versions += 1
            print(f"  ✓ 导入: {version_data['display_name']} ({version_data['name']}) - {version_data['publisher']}")
        
        db.commit()
        print(f"\n教材版本数据导入完成: 成功 {imported_versions} 个，跳过 {skipped_versions} 个")
        
        # 3. 导入成就数据
        print("\n" + "="*60)
        print("\n【3/3】导入成就数据...")
        achievements = get_achievements()
        imported_achievements = 0
        skipped_achievements = 0
        
        for achievement_data in achievements:
            existing = db.query(Achievement).filter(
                Achievement.name == achievement_data["name"]
            ).first()
            
            if existing:
                print(f"  ⊘ 跳过（已存在）: {achievement_data['name']}")
                skipped_achievements += 1
                continue
            
            achievement = Achievement(
                id=uuid.uuid4(),
                name=achievement_data["name"],
                description=achievement_data["description"],
                icon_url=achievement_data["icon_url"],
                trigger_condition=achievement_data["trigger_condition"],
                points=achievement_data["points"]
            )
            db.add(achievement)
            imported_achievements += 1
            print(f"  ✓ 导入: {achievement_data['name']} ({achievement_data['points']}积分) - {achievement_data['description']}")
        
        db.commit()
        print(f"\n成就数据导入完成: 成功 {imported_achievements} 个，跳过 {skipped_achievements} 个")
        
        # 总结
        print("\n" + "="*60)
        print("【导入总结】")
        print("="*60)
        print(f"学段数据:     成功 {imported_grades} 个，跳过 {skipped_grades} 个")
        print(f"教材版本:     成功 {imported_versions} 个，跳过 {skipped_versions} 个")
        print(f"成就数据:     成功 {imported_achievements} 个，跳过 {skipped_achievements} 个")
        print(f"总计:        成功 {imported_grades + imported_versions + imported_achievements} 条")
        print("="*60)
        
    except Exception as e:
        db.rollback()
        print(f"\n导入失败：{e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    import sys
    
    # 可以通过命令行参数指定管理员用户名
    admin_username = sys.argv[1] if len(sys.argv) > 1 else "admin"
    
    print("="*60)
    print("基础数据批量导入工具")
    print("包含：学段、教材版本、成就")
    print("="*60)
    print()
    
    import_basic_data(admin_username)
