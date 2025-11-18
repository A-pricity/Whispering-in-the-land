"""
获取测试用户信息
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal
from models import User

db = SessionLocal()

try:
    # 查找教师用户
    teachers = db.query(User).filter(User.role == 'teacher').all()
    
    if teachers:
        print("找到的教师用户:")
        for teacher in teachers:
            print(f"  - 用户名: {teacher.username}")
            print(f"    ID: {teacher.id}")
            print(f"    角色: {teacher.role}")
            print()
    else:
        print("没有找到教师用户")
        
        # 创建一个测试教师
        from auth import get_password_hash
        
        test_teacher = User(
            username="testteacher",
            email="testteacher@example.com",
            hashed_password=get_password_hash("password123"),
            role="teacher"
        )
        db.add(test_teacher)
        db.commit()
        print("✓ 创建测试教师成功")
        print(f"  用户名: testteacher")
        print(f"  密码: password123")
        
finally:
    db.close()
