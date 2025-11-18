"""
快速测试错题本统计逻辑
直接查询数据库验证统计是否正确
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from database import SessionLocal
from models import WrongQuestion, Exercise, User
from sqlalchemy import func

def test_stats():
    """测试统计逻辑"""
    db = SessionLocal()
    
    try:
        # 获取第一个学生用户
        student = db.query(User).filter(User.role == 'student').first()
        
        if not student:
            print("❌ 没有找到学生用户")
            return
        
        print(f"测试用户: {student.username} (ID: {student.id})")
        print("=" * 60)
        
        # 1. 总错题数
        total_count = db.query(WrongQuestion).filter(
            WrongQuestion.user_id == student.id
        ).count()
        print(f"\n📊 总错题数: {total_count}")
        
        # 2. 已掌握数量
        mastered_count = db.query(WrongQuestion).filter(
            WrongQuestion.user_id == student.id,
            WrongQuestion.is_mastered == True
        ).count()
        print(f"✅ 已掌握: {mastered_count}")
        
        # 3. 未掌握数量
        not_mastered_count = db.query(WrongQuestion).filter(
            WrongQuestion.user_id == student.id,
            WrongQuestion.is_mastered == False
        ).count()
        print(f"⏳ 待掌握: {not_mastered_count}")
        
        # 验证
        if mastered_count + not_mastered_count == total_count:
            print("\n✅ 统计一致性检查通过")
        else:
            print(f"\n❌ 统计不一致: {mastered_count} + {not_mastered_count} ≠ {total_count}")
        
        # 4. 按题型统计
        print("\n" + "=" * 60)
        print("📈 按题型统计:")
        type_stats = db.query(
            Exercise.question_type,
            func.count(WrongQuestion.id).label('total'),
            func.sum(func.cast(WrongQuestion.is_mastered, db.Integer)).label('mastered')
        ).join(
            WrongQuestion, Exercise.id == WrongQuestion.question_id
        ).filter(
            WrongQuestion.user_id == student.id
        ).group_by(
            Exercise.question_type
        ).all()
        
        for stat in type_stats:
            mastered = int(stat.mastered) if stat.mastered else 0
            not_mastered = stat.total - mastered
            print(f"  {stat.question_type.value}:")
            print(f"    总数: {stat.total}, 已掌握: {mastered}, 待掌握: {not_mastered}")
        
        # 5. 显示前5道错题的详细信息
        print("\n" + "=" * 60)
        print("📝 错题详情（前5道）:")
        wrong_questions = db.query(WrongQuestion).filter(
            WrongQuestion.user_id == student.id
        ).limit(5).all()
        
        for i, wq in enumerate(wrong_questions, 1):
            exercise = db.query(Exercise).filter(Exercise.id == wq.question_id).first()
            status = "✅ 已掌握" if wq.is_mastered else "⏳ 待掌握"
            print(f"\n  {i}. {status}")
            if exercise:
                print(f"     题目: {exercise.question_text[:50]}...")
                print(f"     题型: {exercise.question_type.value}")
            print(f"     错误次数: {wq.wrong_count}")
        
    except Exception as e:
        print(f"❌ 错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    print("🔍 错题本统计测试")
    print("=" * 60)
    test_stats()
    print("\n" + "=" * 60)
    print("✅ 测试完成")
