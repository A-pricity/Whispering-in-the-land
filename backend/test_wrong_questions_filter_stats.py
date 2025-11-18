"""
测试错题本筛选后的统计数据是否正确
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from fastapi.testclient import TestClient
from main import app
from database import get_db, Base, engine
from models import User, WrongQuestion, Exercise, Poetry, QuestionType
from auth import get_password_hash
from sqlalchemy.orm import Session
import uuid

# 创建测试数据库
Base.metadata.create_all(bind=engine)

client = TestClient(app)

def setup_test_data(db: Session):
    """创建测试数据"""
    # 创建测试用户
    test_user = User(
        id=uuid.uuid4(),
        username="test_user",
        email="test@example.com",
        hashed_password=get_password_hash("password123"),
        role="student"
    )
    db.add(test_user)
    
    # 创建两首诗词
    poetry1 = Poetry(
        id=uuid.uuid4(),
        title="静夜思",
        author="李白",
        content="床前明月光，疑是地上霜。举头望明月，低头思故乡。",
        dynasty="唐"
    )
    poetry2 = Poetry(
        id=uuid.uuid4(),
        title="春晓",
        author="孟浩然",
        content="春眠不觉晓，处处闻啼鸟。夜来风雨声，花落知多少。",
        dynasty="唐"
    )
    db.add_all([poetry1, poetry2])
    
    # 创建题目
    exercises = []
    for i in range(5):
        ex = Exercise(
            id=uuid.uuid4(),
            poetry_id=poetry1.id if i < 3 else poetry2.id,
            question_text=f"测试题目 {i+1}",
            question_type=QuestionType.CHOICE if i % 2 == 0 else QuestionType.FILL_BLANK,
            correct_answer="正确答案",
            difficulty="medium"
        )
        exercises.append(ex)
        db.add(ex)
    
    db.commit()
    
    # 创建错题
    # 诗词1: 3道题 (2道已掌握, 1道未掌握)
    # 诗词2: 2道题 (1道已掌握, 1道未掌握)
    wrong_questions = [
        WrongQuestion(
            id=uuid.uuid4(),
            user_id=test_user.id,
            question_id=exercises[0].id,  # 诗词1, 选择题
            wrong_answer="错误答案1",
            is_mastered=True
        ),
        WrongQuestion(
            id=uuid.uuid4(),
            user_id=test_user.id,
            question_id=exercises[1].id,  # 诗词1, 填空题
            wrong_answer="错误答案2",
            is_mastered=True
        ),
        WrongQuestion(
            id=uuid.uuid4(),
            user_id=test_user.id,
            question_id=exercises[2].id,  # 诗词1, 选择题
            wrong_answer="错误答案3",
            is_mastered=False
        ),
        WrongQuestion(
            id=uuid.uuid4(),
            user_id=test_user.id,
            question_id=exercises[3].id,  # 诗词2, 填空题
            wrong_answer="错误答案4",
            is_mastered=True
        ),
        WrongQuestion(
            id=uuid.uuid4(),
            user_id=test_user.id,
            question_id=exercises[4].id,  # 诗词2, 选择题
            wrong_answer="错误答案5",
            is_mastered=False
        ),
    ]
    
    for wq in wrong_questions:
        db.add(wq)
    
    db.commit()
    
    return test_user, poetry1, poetry2, exercises


def test_wrong_questions_stats():
    """测试错题统计"""
    db = next(get_db())
    
    try:
        # 设置测试数据
        test_user, poetry1, poetry2, exercises = setup_test_data(db)
        
        # 登录获取token
        login_response = client.post("/api/v1/auth/login", data={
            "username": "test_user",
            "password": "password123"
        })
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        print("\n=== 测试1: 无筛选条件 ===")
        response = client.get("/api/v1/wrong-questions", headers=headers)
        assert response.status_code == 200
        data = response.json()
        print(f"总错题数: {data['total']}")
        print(f"已掌握: {data['mastered_count']}")
        print(f"待掌握: {data['total'] - data['mastered_count']}")
        assert data['total'] == 5, f"期望总数5，实际{data['total']}"
        assert data['mastered_count'] == 3, f"期望已掌握3，实际{data['mastered_count']}"
        
        print("\n=== 测试2: 筛选诗词1 ===")
        response = client.get(
            f"/api/v1/wrong-questions?poetry_id={poetry1.id}",
            headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        print(f"总错题数: {data['total']}")
        print(f"已掌握: {data['mastered_count']}")
        print(f"待掌握: {data['total'] - data['mastered_count']}")
        assert data['total'] == 3, f"期望总数3，实际{data['total']}"
        assert data['mastered_count'] == 2, f"期望已掌握2，实际{data['mastered_count']}"
        
        print("\n=== 测试3: 筛选诗词2 ===")
        response = client.get(
            f"/api/v1/wrong-questions?poetry_id={poetry2.id}",
            headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        print(f"总错题数: {data['total']}")
        print(f"已掌握: {data['mastered_count']}")
        print(f"待掌握: {data['total'] - data['mastered_count']}")
        assert data['total'] == 2, f"期望总数2，实际{data['total']}"
        assert data['mastered_count'] == 1, f"期望已掌握1，实际{data['mastered_count']}"
        
        print("\n=== 测试4: 筛选选择题 ===")
        response = client.get(
            "/api/v1/wrong-questions?question_type=choice",
            headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        print(f"总错题数: {data['total']}")
        print(f"已掌握: {data['mastered_count']}")
        print(f"待掌握: {data['total'] - data['mastered_count']}")
        assert data['total'] == 3, f"期望总数3，实际{data['total']}"
        assert data['mastered_count'] == 1, f"期望已掌握1，实际{data['mastered_count']}"
        
        print("\n=== 测试5: 筛选填空题 ===")
        response = client.get(
            "/api/v1/wrong-questions?question_type=fill_blank",
            headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        print(f"总错题数: {data['total']}")
        print(f"已掌握: {data['mastered_count']}")
        print(f"待掌握: {data['total'] - data['mastered_count']}")
        assert data['total'] == 2, f"期望总数2，实际{data['total']}"
        assert data['mastered_count'] == 2, f"期望已掌握2，实际{data['mastered_count']}"
        
        print("\n=== 测试6: 筛选已掌握 ===")
        response = client.get(
            "/api/v1/wrong-questions?is_mastered=true",
            headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        print(f"总错题数: {data['total']}")
        print(f"已掌握: {data['mastered_count']}")
        print(f"待掌握: {data['total'] - data['mastered_count']}")
        assert data['total'] == 3, f"期望总数3，实际{data['total']}"
        assert data['mastered_count'] == 3, f"期望已掌握3，实际{data['mastered_count']}"
        
        print("\n=== 测试7: 筛选未掌握 ===")
        response = client.get(
            "/api/v1/wrong-questions?is_mastered=false",
            headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        print(f"总错题数: {data['total']}")
        print(f"已掌握: {data['mastered_count']}")
        print(f"待掌握: {data['total'] - data['mastered_count']}")
        assert data['total'] == 2, f"期望总数2，实际{data['total']}"
        assert data['mastered_count'] == 0, f"期望已掌握0，实际{data['mastered_count']}"
        
        print("\n✅ 所有测试通过！")
        
    finally:
        # 清理测试数据
        db.query(WrongQuestion).delete()
        db.query(Exercise).delete()
        db.query(Poetry).delete()
        db.query(User).filter(User.username == "test_user").delete()
        db.commit()
        db.close()


if __name__ == "__main__":
    test_wrong_questions_stats()
