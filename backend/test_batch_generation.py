"""
测试批量生成练习题API
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from uuid import uuid4
import json

from main import app
from database import Base, get_db
from models import User, Poetry, UserRole, GradeLevel
from auth import get_password_hash, create_access_token

# 创建测试数据库
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_batch_generation.db"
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


@pytest.fixture(scope="module")
def setup_database():
    """设置测试数据库"""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def test_teacher(setup_database):
    """创建测试教师用户"""
    db = TestingSessionLocal()
    
    # 创建教师用户
    teacher = User(
        id=uuid4(),
        username="test_teacher",
        email="teacher@test.com",
        password_hash=get_password_hash("password123"),
        role=UserRole.TEACHER
    )
    db.add(teacher)
    db.commit()
    db.refresh(teacher)
    
    # 生成访问令牌
    token = create_access_token(data={"sub": teacher.username})
    
    yield {"user": teacher, "token": token}
    
    db.close()


@pytest.fixture
def test_poetries(setup_database, test_teacher):
    """创建测试诗词"""
    db = TestingSessionLocal()
    teacher = test_teacher["user"]
    
    poetries = []
    poetry_data = [
        {
            "title": "静夜思",
            "author": "李白",
            "dynasty": "唐",
            "content": "床前明月光，疑是地上霜。举头望明月，低头思故乡。",
            "translation": "明亮的月光洒在床前的窗户纸上，好像地上泛起了一层霜。",
            "grade_level": GradeLevel.PRIMARY
        },
        {
            "title": "春晓",
            "author": "孟浩然",
            "dynasty": "唐",
            "content": "春眠不觉晓，处处闻啼鸟。夜来风雨声，花落知多少。",
            "translation": "春日里贪睡不知不觉天已破晓，到处是鸟儿清脆的叫声。",
            "grade_level": GradeLevel.PRIMARY
        }
    ]
    
    for data in poetry_data:
        poetry = Poetry(
            id=uuid4(),
            user_id=teacher.id,
            is_public=True,
            **data
        )
        db.add(poetry)
        poetries.append(poetry)
    
    db.commit()
    
    for poetry in poetries:
        db.refresh(poetry)
    
    yield poetries
    
    db.close()


def test_batch_generate_endpoint_structure(test_teacher, test_poetries):
    """测试批量生成接口的基本结构"""
    token = test_teacher["token"]
    poetry_ids = [str(p.id) for p in test_poetries]
    
    # 准备请求数据
    request_data = {
        "poetry_ids": poetry_ids,
        "question_config": {
            "choice_count": 3,
            "fill_blank_count": 2,
            "short_answer_count": 1,
            "difficulty": "medium",
            "custom_requirements": "重点考查诗词理解"
        }
    }
    
    # 发送请求
    response = client.post(
        "/api/v1/exercises/generate-batch",
        json=request_data,
        headers={"Authorization": f"Bearer {token}"}
    )
    
    # 验证响应
    assert response.status_code == 202, f"Expected 202, got {response.status_code}: {response.text}"
    
    data = response.json()
    assert "message" in data
    assert "task_id" in data
    assert "ai_task_id" in data
    assert "poetry_id" in data
    
    print(f"✓ 批量生成任务已触发")
    print(f"  Task ID: {data['task_id']}")
    print(f"  AI Task ID: {data['ai_task_id']}")
    print(f"  Message: {data['message']}")


def test_batch_generate_validation(test_teacher, test_poetries):
    """测试批量生成接口的参数验证"""
    token = test_teacher["token"]
    
    # 测试空诗词列表
    response = client.post(
        "/api/v1/exercises/generate-batch",
        json={
            "poetry_ids": [],
            "question_config": {
                "choice_count": 3
            }
        },
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 422  # Validation error
    
    # 测试无效的题目配置（所有计数都为0）
    response = client.post(
        "/api/v1/exercises/generate-batch",
        json={
            "poetry_ids": [str(test_poetries[0].id)],
            "question_config": {
                "choice_count": 0,
                "fill_blank_count": 0,
                "short_answer_count": 0
            }
        },
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 400
    assert "至少需要生成一种类型的题目" in response.json()["detail"]
    
    print("✓ 参数验证测试通过")


def test_batch_generate_unauthorized(test_poetries):
    """测试未授权访问"""
    poetry_ids = [str(p.id) for p in test_poetries]
    
    response = client.post(
        "/api/v1/exercises/generate-batch",
        json={
            "poetry_ids": poetry_ids,
            "question_config": {
                "choice_count": 3
            }
        }
    )
    
    assert response.status_code == 401
    print("✓ 未授权访问测试通过")


def test_batch_generate_request_format(test_teacher, test_poetries):
    """测试请求格式的灵活性"""
    token = test_teacher["token"]
    poetry_ids = [str(p.id) for p in test_poetries]
    
    # 测试只生成选择题
    response = client.post(
        "/api/v1/exercises/generate-batch",
        json={
            "poetry_ids": poetry_ids,
            "question_config": {
                "choice_count": 5,
                "fill_blank_count": 0,
                "short_answer_count": 0
            }
        },
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 202
    
    # 测试只生成填空题和简答题
    response = client.post(
        "/api/v1/exercises/generate-batch",
        json={
            "poetry_ids": poetry_ids,
            "question_config": {
                "choice_count": 0,
                "fill_blank_count": 3,
                "short_answer_count": 2
            }
        },
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 202
    
    print("✓ 请求格式灵活性测试通过")


if __name__ == "__main__":
    print("运行批量生成API测试...")
    print("=" * 60)
    
    # 运行测试
    pytest.main([__file__, "-v", "-s"])
