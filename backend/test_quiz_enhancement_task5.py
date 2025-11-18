"""
测试任务5：测验创建和更新接口扩展
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from uuid import uuid4

from main import app
from database import Base, get_db
from models import User, Poetry, Exercise, Quiz, QuizPoetry, QuizQuestion, UserRole, GradeLevel, QuestionType
from auth import create_access_token

# 测试数据库配置
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_quiz_task5.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture(scope="function")
def setup_database():
    """设置测试数据库"""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def test_user(setup_database):
    """创建测试用户"""
    db = TestingSessionLocal()
    user = User(
        id=uuid4(),
        username="testteacher",
        email="teacher@test.com",
        password_hash="hashed_password",
        role=UserRole.TEACHER
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    db.close()
    return user


@pytest.fixture
def test_poetries(setup_database, test_user):
    """创建测试诗词"""
    db = TestingSessionLocal()
    poetry1 = Poetry(
        id=uuid4(),
        title="静夜思",
        author="李白",
        dynasty="唐",
        content="床前明月光，疑是地上霜。举头望明月，低头思故乡。",
        grade_level=GradeLevel.PRIMARY,
        user_id=test_user.id,
        is_public=True
    )
    poetry2 = Poetry(
        id=uuid4(),
        title="春晓",
        author="孟浩然",
        dynasty="唐",
        content="春眠不觉晓，处处闻啼鸟。夜来风雨声，花落知多少。",
        grade_level=GradeLevel.PRIMARY,
        user_id=test_user.id,
        is_public=True
    )
    db.add(poetry1)
    db.add(poetry2)
    db.commit()
    db.refresh(poetry1)
    db.refresh(poetry2)
    poetries = [poetry1, poetry2]
    db.close()
    return poetries


@pytest.fixture
def test_exercises(setup_database, test_user, test_poetries):
    """创建测试练习题"""
    db = TestingSessionLocal()
    exercises = []
    
    for poetry in test_poetries:
        exercise = Exercise(
            id=uuid4(),
            poetry_id=poetry.id,
            question_type=QuestionType.CHOICE,
            question_text=f"《{poetry.title}》的作者是谁？",
            options={"A": poetry.author, "B": "杜甫", "C": "白居易", "D": "王维"},
            correct_answer="A",
            explanation=f"{poetry.author}是唐代著名诗人",
            difficulty=1,
            user_id=test_user.id
        )
        db.add(exercise)
        exercises.append(exercise)
    
    db.commit()
    for ex in exercises:
        db.refresh(ex)
    db.close()
    return exercises


@pytest.fixture
def auth_headers(test_user):
    """生成认证头"""
    token = create_access_token(data={"sub": test_user.username})
    return {"Authorization": f"Bearer {token}"}


def test_create_single_poetry_quiz(auth_headers, test_poetries, test_exercises):
    """测试创建单首诗词测验"""
    poetry = test_poetries[0]
    exercise = test_exercises[0]
    
    quiz_data = {
        "title": "静夜思测验",
        "description": "测试单首诗词测验创建",
        "quiz_type": "single",
        "poetry_ids": [str(poetry.id)],
        "time_limit": 30,
        "total_score": 100,
        "pass_score": 60,
        "questions": [
            {
                "exercise_id": str(exercise.id),
                "poetry_id": str(poetry.id),
                "source_exercise_id": str(exercise.id),
                "order": 1
            }
        ]
    }
    
    response = client.post("/api/v1/quizzes", json=quiz_data, headers=auth_headers)
    
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "静夜思测验"
    assert data["quiz_type"] == "single"
    assert data["poetry_id"] == str(poetry.id)
    assert len(data["poetries"]) == 1
    assert data["poetries"][0]["id"] == str(poetry.id)
    assert len(data["questions"]) == 1
    assert data["total_score"] == 100
    assert data["pass_score"] == 60


def test_create_comprehensive_quiz(auth_headers, test_poetries, test_exercises):
    """测试创建综合测验"""
    quiz_data = {
        "title": "唐诗综合测验",
        "description": "测试综合测验创建",
        "quiz_type": "comprehensive",
        "poetry_ids": [str(p.id) for p in test_poetries],
        "time_limit": 60,
        "total_score": 100,
        "pass_score": 70,
        "questions": [
            {
                "exercise_id": str(test_exercises[0].id),
                "poetry_id": str(test_poetries[0].id),
                "source_exercise_id": str(test_exercises[0].id),
                "order": 1
            },
            {
                "exercise_id": str(test_exercises[1].id),
                "poetry_id": str(test_poetries[1].id),
                "source_exercise_id": str(test_exercises[1].id),
                "order": 2
            }
        ]
    }
    
    response = client.post("/api/v1/quizzes", json=quiz_data, headers=auth_headers)
    
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "唐诗综合测验"
    assert data["quiz_type"] == "comprehensive"
    assert len(data["poetries"]) == 2
    assert len(data["questions"]) == 2
    assert data["total_score"] == 100
    assert data["pass_score"] == 70


def test_get_quiz_with_poetries(auth_headers, test_poetries, test_exercises):
    """测试获取测验详情（包含诗词列表）"""
    # 先创建测验
    quiz_data = {
        "title": "测试测验",
        "quiz_type": "comprehensive",
        "poetry_ids": [str(p.id) for p in test_poetries],
        "questions": [
            {
                "exercise_id": str(test_exercises[0].id),
                "poetry_id": str(test_poetries[0].id),
                "order": 1
            }
        ]
    }
    
    create_response = client.post("/api/v1/quizzes", json=quiz_data, headers=auth_headers)
    assert create_response.status_code == 201
    quiz_id = create_response.json()["id"]
    
    # 获取测验详情
    response = client.get(f"/api/v1/quizzes/{quiz_id}", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == quiz_id
    assert len(data["poetries"]) == 2
    assert all("title" in p and "author" in p for p in data["poetries"])


def test_update_quiz_poetry_ids(auth_headers, test_poetries, test_exercises):
    """测试更新测验的诗词关联"""
    # 创建测验
    quiz_data = {
        "title": "初始测验",
        "quiz_type": "single",
        "poetry_ids": [str(test_poetries[0].id)],
        "questions": [
            {
                "exercise_id": str(test_exercises[0].id),
                "poetry_id": str(test_poetries[0].id),
                "order": 1
            }
        ]
    }
    
    create_response = client.post("/api/v1/quizzes", json=quiz_data, headers=auth_headers)
    quiz_id = create_response.json()["id"]
    
    # 更新诗词关联
    update_data = {
        "quiz_type": "comprehensive",
        "poetry_ids": [str(p.id) for p in test_poetries]
    }
    
    response = client.patch(f"/api/v1/quizzes/{quiz_id}", json=update_data, headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["quiz_type"] == "comprehensive"
    assert len(data["poetries"]) == 2


def test_create_quiz_validation_single_type(auth_headers, test_poetries):
    """测试单首诗词测验验证（只能选择一首诗词）"""
    quiz_data = {
        "title": "错误测验",
        "quiz_type": "single",
        "poetry_ids": [str(p.id) for p in test_poetries]  # 错误：单首测验选择了多首诗词
    }
    
    response = client.post("/api/v1/quizzes", json=quiz_data, headers=auth_headers)
    
    assert response.status_code == 422  # Validation error


def test_create_quiz_validation_comprehensive_type(auth_headers, test_poetries):
    """测试综合测验验证（至少需要两首诗词）"""
    quiz_data = {
        "title": "错误测验",
        "quiz_type": "comprehensive",
        "poetry_ids": [str(test_poetries[0].id)]  # 错误：综合测验只选择了一首诗词
    }
    
    response = client.post("/api/v1/quizzes", json=quiz_data, headers=auth_headers)
    
    assert response.status_code == 422  # Validation error


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
