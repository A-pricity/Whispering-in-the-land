#!/usr/bin/env python3
"""
创建测试数据
"""
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from database import SessionLocal
from models import User, Class, ClassMembership, UserRole, MembershipStatus
from auth import hash_password
import uuid
from datetime import datetime

def create_test_data():
    """创建测试数据"""
    db = SessionLocal()
    
    try:
        # 检查是否已有测试用户
        teacher = db.query(User).filter(User.username == "teacher1").first()
        student = db.query(User).filter(User.username == "student1").first()
        
        if not teacher:
            # 创建教师用户
            teacher = User(
                username="teacher1",
                email="teacher1@example.com",
                password_hash=hash_password("password123"),
                role=UserRole.TEACHER
            )
            db.add(teacher)
            print("创建教师用户: teacher1")
        
        if not student:
            # 创建学生用户
            student = User(
                username="student1",
                email="student1@example.com",
                password_hash=hash_password("password123"),
                role=UserRole.STUDENT
            )
            db.add(student)
            print("创建学生用户: student1")
        
        db.commit()
        db.refresh(teacher)
        db.refresh(student)
        
        # 检查是否已有测试班级
        test_class = db.query(Class).filter(Class.name == "test1").first()
        
        if not test_class:
            # 创建测试班级
            test_class = Class(
                name="test1",
                description="小学一年级",
                invite_code="9WSWLG",
                teacher_id=teacher.id
            )
            db.add(test_class)
            db.commit()
            db.refresh(test_class)
            print(f"创建测试班级: {test_class.name} (邀请码: {test_class.invite_code})")
        
        # 检查学生是否已在班级中
        membership = db.query(ClassMembership).filter(
            ClassMembership.class_id == test_class.id,
            ClassMembership.student_id == student.id
        ).first()
        
        if not membership:
            # 创建班级成员关系（已批准）
            membership = ClassMembership(
                class_id=test_class.id,
                student_id=student.id,
                status=MembershipStatus.APPROVED,
                approved_at=datetime.utcnow()
            )
            db.add(membership)
            db.commit()
            print("学生已加入班级并被批准")
        elif membership.status == MembershipStatus.PENDING:
            # 如果是待审核状态，批准它
            membership.status = MembershipStatus.APPROVED
            membership.approved_at = datetime.utcnow()
            db.commit()
            print("批准学生加入班级")
        
        print("\n测试数据创建完成！")
        print("教师账号: teacher1 / password123")
        print("学生账号: student1 / password123")
        print(f"班级邀请码: {test_class.invite_code}")
        
    except Exception as e:
        db.rollback()
        print(f"创建测试数据失败: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    create_test_data()