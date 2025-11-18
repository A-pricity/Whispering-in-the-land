"""
诊断错题本统计问题
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from sqlalchemy import text
from database import SessionLocal

def diagnose():
    """诊断数据"""
    db = SessionLocal()
    
    try:
        print("=" * 80)
        print("错题本数据诊断")
        print("=" * 80)
        
        # 1. 检查 NULL 值
        print("\n1. 检查 is_mastered 为 NULL 的记录:")
        result = db.execute(text("""
            SELECT COUNT(*) as null_count
            FROM wrong_questions
            WHERE is_mastered IS NULL
        """))
        null_count = result.fetchone()[0]
        if null_count > 0:
            print(f"   ⚠️  发现 {null_count} 条 is_mastered 为 NULL 的记录")
        else:
            print(f"   ✅ 没有 NULL 值")
        
        # 2. 统计各种状态
        print("\n2. 统计各种状态的数量:")
        result = db.execute(text("""
            SELECT 
                is_mastered,
                COUNT(*) as count
            FROM wrong_questions
            GROUP BY is_mastered
            ORDER BY is_mastered
        """))
        for row in result:
            status = "NULL" if row[0] is None else ("已掌握" if row[0] else "待掌握")
            print(f"   {status}: {row[1]}")
        
        # 3. 检查孤立记录（question_id 指向不存在的 Exercise）
        print("\n3. 检查孤立记录:")
        result = db.execute(text("""
            SELECT COUNT(*) as orphan_count
            FROM wrong_questions wq
            LEFT JOIN exercises e ON wq.question_id = e.id
            WHERE e.id IS NULL
        """))
        orphan_count = result.fetchone()[0]
        if orphan_count > 0:
            print(f"   ⚠️  发现 {orphan_count} 条孤立记录（question_id 指向不存在的题目）")
        else:
            print(f"   ✅ 没有孤立记录")
        
        # 4. 检查每个用户的统计
        print("\n4. 按用户统计:")
        result = db.execute(text("""
            SELECT 
                u.username,
                u.id as user_id,
                COUNT(wq.id) as total,
                SUM(CASE WHEN wq.is_mastered = true THEN 1 ELSE 0 END) as mastered,
                SUM(CASE WHEN wq.is_mastered = false THEN 1 ELSE 0 END) as not_mastered,
                SUM(CASE WHEN wq.is_mastered IS NULL THEN 1 ELSE 0 END) as null_mastered
            FROM users u
            LEFT JOIN wrong_questions wq ON u.id = wq.user_id
            WHERE u.role = 'student'
            GROUP BY u.id, u.username
            HAVING COUNT(wq.id) > 0
            ORDER BY total DESC
            LIMIT 10
        """))
        
        print(f"   {'用户名':<15} {'总数':>6} {'已掌握':>8} {'待掌握':>8} {'NULL':>6} {'验证':>8}")
        print(f"   {'-'*15} {'-'*6} {'-'*8} {'-'*8} {'-'*6} {'-'*8}")
        
        for row in result:
            username, user_id, total, mastered, not_mastered, null_mastered = row
            check = "✅" if (mastered + not_mastered + null_mastered == total) else "❌"
            print(f"   {username:<15} {total:>6} {mastered:>8} {not_mastered:>8} {null_mastered:>6} {check:>8}")
        
        # 5. 模拟 API 查询
        print("\n5. 模拟 API 查询（第一个有错题的用户）:")
        result = db.execute(text("""
            SELECT u.id, u.username
            FROM users u
            JOIN wrong_questions wq ON u.id = wq.user_id
            WHERE u.role = 'student'
            LIMIT 1
        """))
        user_row = result.fetchone()
        
        if user_row:
            user_id, username = user_row
            print(f"   用户: {username} (ID: {user_id})")
            
            # 模拟主查询
            result = db.execute(text("""
                SELECT COUNT(*)
                FROM wrong_questions wq
                JOIN exercises e ON wq.question_id = e.id
                WHERE wq.user_id = :user_id
            """), {"user_id": user_id})
            api_total = result.fetchone()[0]
            
            # 模拟 mastered_count 查询
            result = db.execute(text("""
                SELECT COUNT(*)
                FROM wrong_questions wq
                JOIN exercises e ON wq.question_id = e.id
                WHERE wq.user_id = :user_id AND wq.is_mastered = true
            """), {"user_id": user_id})
            api_mastered = result.fetchone()[0]
            
            print(f"   API total: {api_total}")
            print(f"   API mastered_count: {api_mastered}")
            print(f"   前端计算的待掌握: {api_total - api_mastered}")
            
            # 实际统计
            result = db.execute(text("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN wq.is_mastered = true THEN 1 ELSE 0 END) as mastered,
                    SUM(CASE WHEN wq.is_mastered = false THEN 1 ELSE 0 END) as not_mastered
                FROM wrong_questions wq
                JOIN exercises e ON wq.question_id = e.id
                WHERE wq.user_id = :user_id
            """), {"user_id": user_id})
            row = result.fetchone()
            actual_total, actual_mastered, actual_not_mastered = row
            
            print(f"\n   实际统计:")
            print(f"   总数: {actual_total}")
            print(f"   已掌握: {actual_mastered}")
            print(f"   待掌握: {actual_not_mastered}")
            
            if api_total == actual_total and api_mastered == actual_mastered:
                print(f"\n   ✅ API 查询结果正确")
            else:
                print(f"\n   ❌ API 查询结果不正确")
                print(f"      total: API={api_total}, 实际={actual_total}")
                print(f"      mastered: API={api_mastered}, 实际={actual_mastered}")
        
        print("\n" + "=" * 80)
        print("诊断完成")
        print("=" * 80)
        
    except Exception as e:
        print(f"❌ 错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    diagnose()
