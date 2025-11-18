"""
测试测验模板下载功能
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from io import BytesIO

from main import app
from database import Base, get_db
from models import User
from auth import hash_password

# 创建测试数据库
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_quiz_template.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建测试数据库表
Base.metadata.create_all(bind=engine)


def override_get_db():
    """覆盖数据库依赖"""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture
def test_user():
    """创建测试用户"""
    db = TestingSessionLocal()
    try:
        # 创建测试用户
        user = User(
            username="test_teacher",
            email="teacher@test.com",
            hashed_password=hash_password("password123"),
            role="teacher"
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    finally:
        db.close()


@pytest.fixture
def auth_headers(test_user):
    """获取认证头"""
    # 登录获取token
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "test_teacher",
            "password": "password123"
        }
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_download_template_success(auth_headers):
    """测试成功下载模板"""
    response = client.get(
        "/api/v1/quizzes/template",
        headers=auth_headers
    )
    
    # 验证响应状态码
    assert response.status_code == 200
    
    # 验证响应头
    assert response.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert "attachment" in response.headers["content-disposition"]
    assert "quiz_import_template.xlsx" in response.headers["content-disposition"]
    
    # 验证文件内容不为空
    assert len(response.content) > 0
    
    # 验证是有效的Excel文件（可以被openpyxl读取）
    try:
        from openpyxl import load_workbook
        wb = load_workbook(BytesIO(response.content))
        
        # 验证工作表存在
        assert "题目导入模板" in wb.sheetnames
        
        ws = wb["题目导入模板"]
        
        # 验证表头
        expected_headers = [
            "题型", "题目内容", "选项A", "选项B", "选项C", "选项D",
            "正确答案", "分值", "难度", "解析"
        ]
        actual_headers = [cell.value for cell in ws[1]]
        assert actual_headers == expected_headers
        
        # 验证有示例数据（至少3行：表头、格式说明、示例）
        assert ws.max_row >= 3
        
        print(f"✓ Template downloaded successfully with {ws.max_row} rows")
        
    except ImportError:
        print("⚠ openpyxl not installed, skipping Excel validation")


def test_download_template_unauthorized():
    """测试未授权访问"""
    response = client.get("/api/v1/quizzes/template")
    
    # 应该返回401未授权
    assert response.status_code == 401


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
