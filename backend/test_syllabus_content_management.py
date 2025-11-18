"""
测试大纲内容管理功能
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from uuid import uuid4
import os

from main import app
from database import Base, get_db
from models import User, Syllabus, TaskStatus, UserRole
from auth import hash_password

# 使用测试数据库
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_syllabus_content.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """覆盖数据库依赖"""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture(scope="module")
def setup_database():
    """设置测试数据库"""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    # 清理测试数据库文件
    if os.path.exists("test_syllabus_content.db"):
        os.remove("test_syllabus_content.db")


@pytest.fixture
def test_user(setup_database):
    """创建测试用户"""
    db = TestingSessionLocal()
    user = User(
        id=uuid4(),
        username="testuser",
        email="test@example.com",
        password_hash=hash_password("testpass123"),
        role=UserRole.TEACHER
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # 登录获取token
    response = client.post(
        "/api/auth/login",
        json={"username": "testuser", "password": "testpass123"}
    )
    token = response.json()["access_token"]
    
    yield {"user": user, "token": token, "db": db}
    
    db.close()


@pytest.fixture
def test_syllabus(test_user):
    """创建测试大纲"""
    db = test_user["db"]
    user = test_user["user"]
    
    syllabus = Syllabus(
        id=uuid4(),
        title="测试大纲.txt",
        file_path="uploads/syllabi/test.txt",
        file_type=".txt",
        file_size=1024,
        user_id=user.id,
        analysis_status=TaskStatus.COMPLETED,
        original_content="这是测试大纲的原始内容。\n包含一些古诗词信息。"
    )
    db.add(syllabus)
    db.commit()
    db.refresh(syllabus)
    
    yield syllabus


def test_update_syllabus_content(test_user, test_syllabus):
    """测试更新大纲内容"""
    token = test_user["token"]
    syllabus_id = test_syllabus.id
    
    # 更新内容
    new_content = "这是更新后的大纲内容。\n包含更多的诗词信息。"
    response = client.patch(
        f"/api/syllabi/{syllabus_id}",
        json={"original_content": new_content},
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["original_content"] == new_content
    assert data["id"] == str(syllabus_id)
    assert "message" in data


def test_update_syllabus_content_unauthorized(test_syllabus):
    """测试未授权更新大纲内容"""
    syllabus_id = test_syllabus.id
    
    response = client.patch(
        f"/api/syllabi/{syllabus_id}",
        json={"original_content": "未授权的更新"}
    )
    
    assert response.status_code == 401


def test_update_nonexistent_syllabus(test_user):
    """测试更新不存在的大纲"""
    token = test_user["token"]
    fake_id = uuid4()
    
    response = client.patch(
        f"/api/syllabi/{fake_id}",
        json={"original_content": "测试内容"},
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 404


def test_get_syllabus_detail_with_content(test_user, test_syllabus):
    """测试获取包含内容的大纲详情"""
    token = test_user["token"]
    syllabus_id = test_syllabus.id
    
    response = client.get(
        f"/api/syllabi/{syllabus_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(syllabus_id)
    assert "original_content" in data
    assert data["original_content"] == test_syllabus.original_content


def test_ai_chat_with_syllabus(test_user, test_syllabus):
    """测试基于大纲的AI对话（需要配置AI密钥）"""
    token = test_user["token"]
    syllabus_id = test_syllabus.id
    
    response = client.post(
        f"/api/syllabi/{syllabus_id}/ai-chat",
        json={
            "message": "请帮我分析这个大纲中的诗词",
            "context": "syllabus"
        },
        headers={"Authorization": f"Bearer {token}"}
    )
    
    # 如果用户未配置AI密钥，应该返回400
    # 如果配置了密钥，应该返回200
    assert response.status_code in [200, 400]
    
    if response.status_code == 400:
        assert "密钥" in response.json()["detail"] or "AI" in response.json()["detail"]


def test_ai_chat_without_content(test_user):
    """测试没有内容的大纲进行AI对话"""
    token = test_user["token"]
    db = test_user["db"]
    user = test_user["user"]
    
    # 创建没有内容的大纲
    syllabus = Syllabus(
        id=uuid4(),
        title="空大纲.txt",
        file_path="uploads/syllabi/empty.txt",
        file_type=".txt",
        file_size=0,
        user_id=user.id,
        analysis_status=TaskStatus.COMPLETED,
        original_content=None
    )
    db.add(syllabus)
    db.commit()
    
    response = client.post(
        f"/api/syllabi/{syllabus.id}/ai-chat",
        json={
            "message": "测试消息",
            "context": "syllabus"
        },
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 400
    assert "内容为空" in response.json()["detail"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
