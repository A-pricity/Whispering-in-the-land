"""检查基础数据"""
from database import SessionLocal
from models import GradeLevelData, TextbookVersion, Achievement

db = SessionLocal()

print("\n" + "="*60)
print("基础数据统计")
print("="*60)

# 学段数据
grade_levels = db.query(GradeLevelData).order_by(GradeLevelData.order).all()
print(f"\n【学段数据】共 {len(grade_levels)} 个:")
for grade in grade_levels:
    print(f"  {grade.order}. {grade.display_name} ({grade.name})")

# 教材版本
textbook_versions = db.query(TextbookVersion).all()
print(f"\n【教材版本】共 {len(textbook_versions)} 个:")
for version in textbook_versions:
    print(f"  • {version.display_name} ({version.name})")
    print(f"    出版社: {version.publisher}")

# 成就数据
achievements = db.query(Achievement).all()
print(f"\n【成就数据】共 {len(achievements)} 个:")

# 按类别分组
categories = {
    "学习类": [],
    "测验类": [],
    "练习类": [],
    "错题本类": [],
    "连续学习类": [],
    "朝代专精类": [],
    "作者专精类": [],
    "教师专属类": []
}

for achievement in achievements:
    trigger_type = achievement.trigger_condition.get("type", "")
    
    if "poetry_learned" in trigger_type:
        categories["学习类"].append(achievement)
    elif "quiz" in trigger_type or "score" in trigger_type:
        categories["测验类"].append(achievement)
    elif "exercises" in trigger_type:
        categories["练习类"].append(achievement)
    elif "mistakes" in trigger_type:
        categories["错题本类"].append(achievement)
    elif "streak" in trigger_type:
        categories["连续学习类"].append(achievement)
    elif "dynasty" in trigger_type:
        categories["朝代专精类"].append(achievement)
    elif "author" in trigger_type:
        categories["作者专精类"].append(achievement)
    elif "class" in trigger_type or "students" in trigger_type or "materials" in trigger_type or "exercises_created" in trigger_type:
        categories["教师专属类"].append(achievement)

for category, items in categories.items():
    if items:
        print(f"\n  {category} ({len(items)}个):")
        for item in items:
            print(f"    • {item.name} ({item.points}积分) - {item.description}")

print("\n" + "="*60)

db.close()
