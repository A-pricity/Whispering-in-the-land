"""
测试最小化的测验创建请求
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi.testclient import TestClient
from main import app
from database import SessionLocal
from models import User, Poetry, Exercise, QuestionType
from auth import create_access_token, hash_password
import json

client = TestClient(app)

# 创建测试数据
db = SessionLocal()

try:
    # 1. 创建或获取测试用户
    test_user = db.query(User).filter(User.username == "testuser").first()
    if not test_user:
        test_user = User(
            username="testuser",
            email="test@example.com",
            password_hash=hash_password("password123"),
            role="teacher"
        )
        db.add(test_user)
        db.commit()
        db.refresh(test_user)
    
    print(f"[OK] 测试用户: {test_user.username} ({test_user.id})")
    
    # 2. 创建或获取测试诗词
    test_poetry = db.query(Poetry).filter(Poetry.user_id == test_user.id).first()
    if not test_poetry:
        test_poetry = Poetry(
            title="测试诗词",
            author="测试作者",
            dynasty="测试朝代",
            content="测试内容",
            user_id=test_user.id
        )
        db.add(test_poetry)
        db.commit()
        db.refresh(test_poetry)
    
    print(f"[OK] 测试诗词: {test_poetry.title} ({test_poetry.id})")
    
    # 3. 创建或获取测试练习题
    test_exercise = db.query(Exercise).filter(
        Exercise.poetry_id == test_poetry.id,
        Exercise.user_id == test_user.id
    ).first()
    
    if not test_exercise:
        test_exercise = Exercise(
            poetry_id=test_poetry.id,
            user_id=test_user.id,
            question_type=QuestionType.CHOICE,
            question_text="这是一道测试题？",
            options={"A": "选项A", "B": "选项B", "C": "选项C", "D": "选项D"},
            correct_answer="A",
            explanation="这是解析",
            difficulty=2
        )
        db.add(test_exercise)
        db.commit()
        db.refresh(test_exercise)
    
    print(f"[OK] 测试练习题: {test_exercise.id}")
    
    # 4. 生成token
    token = create_access_token(data={"sub": test_user.username})
    headers = {"Authorization": f"Bearer {token}"}
    
    # 5. 测试最小化的请求
    print("\n" + "="*60)
    print("测试1: 最小化请求（只有必需字段）")
    print("="*60)
    
    minimal_data = {
        "quiz_type": "single",
        "poetry_ids": [str(test_poetry.id)],
        "title": "测试测验",
        "questions": [
            {
                "exercise_id": str(test_exercise.id),
                "poetry_id": str(test_poetry.id),
                "order": 0
            }
        ]
    }
    
    print("\n请求数据:")
    print(json.dumps(minimal_data, indent=2))
    
    response = client.post("/api/v1/quizzes", json=minimal_data, headers=headers)
    
    print(f"\n响应状态码: {response.status_code}")
    print(f"响应内容:")
    print(json.dumps(response.json(), indent=2, ensure_ascii=False, default=str))
    
    if response.status_code != 201:
        print("\n✗ 测试失败")
        if "detail" in response.json():
            print("\n验证错误详情:")
            for error in response.json()["detail"]:
                print(f"  字段: {'.'.join(map(str, error.get('loc', [])))}")
                print(f"  错误: {error.get('msg', '')}")
                print(f"  类型: {error.get('type', '')}")
    else:
        print("\n✓ 测试成功！")
    
    # 6. 测试完整请求
    print("\n" + "="*60)
    print("测试2: 完整请求（包含所有字段）")
    print("="*60)
    
    full_data = {
        "quiz_type": "single",
        "poetry_ids": [str(test_poetry.id)],
        "title": "完整测试测验",
        "description": "这是描述",
        "time_limit": 0,
        "total_score": 100,
        "pass_score": 60,
        "class_id": None,
        "start_time": None,
        "end_time": None,
        "questions": [
            {
                "exercise_id": str(test_exercise.id),
                "poetry_id": str(test_poetry.id),
                "source_exercise_id": str(test_exercise.id),
                "order": 0
            }
        ]
    }
    
    print("\n请求数据:")
    print(json.dumps(full_data, indent=2))
    
    response = client.post("/api/v1/quizzes", json=full_data, headers=headers)
    
    print(f"\n响应状态码: {response.status_code}")
    print(f"响应内容:")
    print(json.dumps(response.json(), indent=2, ensure_ascii=False, default=str))
    
    if response.status_code != 201:
        print("\n✗ 测试失败")
        if "detail" in response.json():
            print("\n验证错误详情:")
            for error in response.json()["detail"]:
                print(f"  字段: {'.'.join(map(str, error.get('loc', [])))}")
                print(f"  错误: {error.get('msg', '')}")
                print(f"  类型: {error.get('type', '')}")
    else:
        print("\n✓ 测试成功！")
    
finally:
    db.close()
