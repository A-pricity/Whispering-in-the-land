"""
测试练习题查询接口增强功能
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from uuid import uuid4

from main import app
from database import Base, get_db
from models import User, Poetry, Exercise, UserRole, QuestionType, GradeLevel
from auth import create_access_token

# 创建测试数据库
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_exercises_query.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建测试客户端
client = TestClient(app)


def override_get_db():
    """覆盖数据库依赖"""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="module", autouse=True)
def setup_database():
    """设置测试数据库"""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def test_user():
    """创建测试用户"""
    db = TestingSessionLocal()
    user = User(
        id=uuid4(),
        username="test_teacher",
        email="teacher@test.com",
        password_hash="hashed_password",
        role=UserRole.TEACHER
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    yield user
    db.close()


@pytest.fixture
def test_poetries(test_user):
    """创建测试诗词"""
    db = TestingSessionLocal()
    poetry1 = Poetry(
        id=uuid4(),
        title="静夜思",
        author="李白",
        dynasty="唐",
        content="床前明月光，疑是地上霜。举头望明月，低头思故乡。",
        grade_level=GradeLevel.PRIMARY,
        user_id=test_user.id
    )
    poetry2 = Poetry(
        id=uuid4(),
        title="春晓",
        author="孟浩然",
        dynasty="唐",
        content="春眠不觉晓，处处闻啼鸟。夜来风雨声，花落知多少。",
        grade_level=GradeLevel.PRIMARY,
        user_id=test_user.id
    )
    db.add(poetry1)
    db.add(poetry2)
    db.commit()
    db.refresh(poetry1)
    db.refresh(poetry2)
    poetries = [poetry1, poetry2]
    yield poetries
    db.close()


@pytest.fixture
def test_exercises(test_user, test_poetries):
    """创建测试练习题"""
    db = TestingSessionLocal()
    exercises = []
    
    # 为第一首诗创建不同类型和难度的题目
    for i in range(3):
        exercise = Exercise(
            id=uuid4(),
            poetry_id=test_poetries[0].id,
            question_type=QuestionType.CHOICE,
            question_text=f"《静夜思》选择题 {i+1}",
            options={"A": "选项A", "B": "选项B", "C": "选项C", "D": "选项D"},
            correct_answer="A",
            difficulty=i + 1,
            user_id=test_user.id
        )
        exercises.append(exercise)
        db.add(exercise)
    
    for i in range(2):
        exercise = Exercise(
            id=uuid4(),
            poetry_id=test_poetries[0].id,
            question_type=QuestionType.FILL_BLANK,
            question_text=f"《静夜思》填空题 {i+1}",
            correct_answer="答案",
            difficulty=2,
            user_id=test_user.id
        )
        exercises.append(exercise)
        db.add(exercise)
    
    # 为第二首诗创建题目
    for i in range(2):
        exercise = Exercise(
            id=uuid4(),
            poetry_id=test_poetries[1].id,
            question_type=QuestionType.SHORT_ANSWER,
            question_text=f"《春晓》简答题 {i+1}",
            correct_answer="答案",
            difficulty=3,
            user_id=test_user.id
        )
        exercises.append(exercise)
        db.add(exercise)
    
    db.commit()
    for ex in exercises:
        db.refresh(ex)
    yield exercises
    db.close()


def test_query_exercises_by_single_poetry(test_user, test_poetries, test_exercises):
    """测试按单个诗词ID查询"""
    token = create_access_token(data={"sub": test_user.username})
    headers = {"Authorization": f"Bearer {token}"}
    
    response = client.get(
        f"/api/v1/exercises?poetry_ids={test_poetries[0].id}",
        headers=headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] == 5  # 3个选择题 + 2个填空题
    assert all(item["poetry_id"] == str(test_poetries[0].id) for item in data["items"])
    assert all(item["poetry_title"] == "静夜思" for item in data["items"])
    assert all(item["poetry_author"] == "李白" for item in data["items"])


def test_query_exercises_by_multiple_poetries(test_user, test_poetries, test_exercises):
    """测试按多个诗词ID查询"""
    token = create_access_token(data={"sub": test_user.username})
    headers = {"Authorization": f"Bearer {token}"}
    
    poetry_ids = f"{test_poetries[0].id},{test_poetries[1].id}"
    response = client.get(
        f"/api/v1/exercises?poetry_ids={poetry_ids}",
        headers=headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 7  # 5个来自第一首诗 + 2个来自第二首诗


def test_query_exercises_by_question_type(test_user, test_poetries, test_exercises):
    """测试按题型筛选"""
    token = create_access_token(data={"sub": test_user.username})
    headers = {"Authorization": f"Bearer {token}"}
    
    response = client.get(
        "/api/v1/exercises?question_type=choice",
        headers=headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 3  # 3个选择题
    assert all(item["question_type"] == "choice" for item in data["items"])


def test_query_exercises_by_difficulty(test_user, test_poetries, test_exercises):
    """测试按难度筛选"""
    token = create_access_token(data={"sub": test_user.username})
    headers = {"Authorization": f"Bearer {token}"}
    
    response = client.get(
        "/api/v1/exercises?difficulty=2",
        headers=headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 3  # 1个选择题 + 2个填空题
    assert all(item["difficulty"] == 2 for item in data["items"])


def test_query_exercises_with_combined_filters(test_user, test_poetries, test_exercises):
    """测试组合筛选"""
    token = create_access_token(data={"sub": test_user.username})
    headers = {"Authorization": f"Bearer {token}"}
    
    response = client.get(
        f"/api/v1/exercises?poetry_ids={test_poetries[0].id}&question_type=choice&difficulty=1",
        headers=headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1  # 只有1个难度为1的选择题
    assert data["items"][0]["question_type"] == "choice"
    assert data["items"][0]["difficulty"] == 1


def test_query_exercises_with_pagination(test_user, test_poetries, test_exercises):
    """测试分页功能"""
    token = create_access_token(data={"sub": test_user.username})
    headers = {"Authorization": f"Bearer {token}"}
    
    # 第一页
    response = client.get(
        "/api/v1/exercises?page=1&page_size=3",
        headers=headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 1
    assert data["page_size"] == 3
    assert len(data["items"]) == 3
    assert data["total"] == 7
    
    # 第二页
    response = client.get(
        "/api/v1/exercises?page=2&page_size=3",
        headers=headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 2
    assert len(data["items"]) == 3


def test_query_exercises_invalid_poetry_id(test_user):
    """测试无效的诗词ID"""
    token = create_access_token(data={"sub": test_user.username})
    headers = {"Authorization": f"Bearer {token}"}
    
    response = client.get(
        "/api/v1/exercises?poetry_ids=invalid-uuid",
        headers=headers
    )
    
    assert response.status_code == 400
    assert "无效的诗词ID格式" in response.json()["detail"]


def test_query_exercises_invalid_question_type(test_user):
    """测试无效的题型"""
    token = create_access_token(data={"sub": test_user.username})
    headers = {"Authorization": f"Bearer {token}"}
    
    response = client.get(
        "/api/v1/exercises?question_type=invalid_type",
        headers=headers
    )
    
    assert response.status_code == 400
    assert "无效的题目类型" in response.json()["detail"]


def test_response_includes_poetry_info(test_user, test_poetries, test_exercises):
    """测试响应包含诗词信息"""
    token = create_access_token(data={"sub": test_user.username})
    headers = {"Authorization": f"Bearer {token}"}
    
    response = client.get(
        f"/api/v1/exercises?poetry_ids={test_poetries[0].id}",
        headers=headers
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # 验证每个练习题都包含诗词信息
    for item in data["items"]:
        assert "poetry_title" in item
        assert "poetry_author" in item
        assert item["poetry_title"] == "静夜思"
        assert item["poetry_author"] == "李白"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
