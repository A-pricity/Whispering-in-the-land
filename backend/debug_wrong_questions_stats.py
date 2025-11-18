"""
调试错题本统计问题
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from database import SessionLocal
from models import WrongQuestion, Exercise, User
from sqlalchemy import func, and_

def debug_stats():
    """调试统计"""
    db = SessionLocal()
    
    try:
        # 获取第一个有错题的学生
        student = db.query(User).join(
            WrongQuestion, User.id == WrongQuestion.user_id
        ).filter(User.role == 'student').first()
        
        if not student:
            print("❌ 没有找到有错题的学生用户")
            return
        
        print(f"调试用户: {student.username} (ID: {student.id})")
        print("=" * 80)
        
        # 1. 总错题数（无筛选）
        total_query = db.query(WrongQuestion).join(Exercise).filter(
            WrongQuestion.user_id == student.id
        )
        total_count = total_query.count()
        print(f"\n📊 总错题数: {total_count}")
        
        # 2. 已掌握数量（无筛选）
        mastered_query = db.query(WrongQuestion).join(Exercise).filter(
            WrongQuestion.user_id == student.id,
            WrongQuestion.is_mastered == True
        )
        mastered_count = mastered_query.count()
        print(f"✅ 已掌握: {mastered_count}")
        
        # 3. 未掌握数量（无筛选）
        not_mastered_query = db.query(WrongQuestion).join(Exercise).filter(
            WrongQuestion.user_id == student.id,
            WrongQuestion.is_mastered == False
        )
        not_mastered_count = not_mastered_query.count()
        print(f"⏳ 待掌握: {not_mastered_count}")
        
        # 验证
        print(f"\n🔍 验证: {mastered_count} + {not_mastered_count} = {mastered_count + not_mastered_count}")
        if mastered_count + not_mastered_count == total_count:
            print("✅ 统计一致")
        else:
            print(f"❌ 统计不一致！期望 {total_count}，实际 {mastered_count + not_mastered_count}")
        
        # 4. 显示所有错题的详细信息
        print("\n" + "=" * 80)
        print("📝 所有错题详情:")
        print("-" * 80)
        
        all_wrong = db.query(WrongQuestion).join(Exercise).filter(
            WrongQuestion.user_id == student.id
        ).all()
        
        mastered_list = []
        not_mastered_list = []
        
        for wq in all_wrong:
            exercise = db.query(Exercise).filter(Exercise.id == wq.question_id).first()
            if wq.is_mastered:
                mastered_list.append(wq)
            else:
                not_mastered_list.append(wq)
            
            status = "✅ 已掌握" if wq.is_mastered else "⏳ 待掌握"
            question_text = exercise.question_text[:40] if exercise else "N/A"
            print(f"{status} | ID: {wq.id} | 题目: {question_text}...")
        
        print("\n" + "=" * 80)
        print(f"📊 手动统计:")
        print(f"   总数: {len(all_wrong)}")
        print(f"   已掌握: {len(mastered_list)}")
        print(f"   待掌握: {len(not_mastered_list)}")
        
        # 5. 检查是否有 NULL 值
        null_mastered = db.query(WrongQuestion).filter(
            WrongQuestion.user_id == student.id,
            WrongQuestion.is_mastered.is_(None)
        ).count()
        
        if null_mastered > 0:
            print(f"\n⚠️  警告: 发现 {null_mastered} 条记录的 is_mastered 字段为 NULL")
        
        # 6. 测试 API 查询逻辑
        print("\n" + "=" * 80)
        print("🔍 测试 API 查询逻辑:")
        print("-" * 80)
        
        # 模拟 API 查询（无筛选状态）
        query = db.query(WrongQuestion).join(Exercise).filter(
            WrongQuestion.user_id == student.id
        )
        api_total = query.count()
        
        # 模拟 mastered_count 计算
        mastered_query = db.query(WrongQuestion).join(Exercise).filter(
            WrongQuestion.user_id == student.id,
            WrongQuestion.is_mastered == True
        )
        api_mastered = mastered_query.count()
        
        print(f"API 返回的 total: {api_total}")
        print(f"API 返回的 mastered_count: {api_mastered}")
        print(f"前端计算的 待掌握: {api_total - api_mastered}")
        
        print("\n" + "=" * 80)
        print("✅ 调试完成")
        
    except Exception as e:
        print(f"❌ 错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    debug_stats()
