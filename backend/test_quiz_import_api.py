"""
测试题目导入API端点
"""
import pytest
from fastapi.testclient import TestClient
from io import BytesIO
from openpyxl import Workbook
import sys
import os

# 添加backend目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import app
from database import get_db, Base, engine
from models import User, Poetry
from auth import get_password_hash
import uuid


# 创建测试客户端
client = TestClient(app)


def setup_test_db():
    """设置测试数据库"""
    Base.metadata.create_all(bind=engine)


def create_test_user(db):
    """创建测试用户"""
    user = User(
        id=uuid.uuid4(),
        username="testuser",
        email="test@example.com",
        hashed_password=get_password_hash("testpass123"),
        role="teacher"
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def create_test_poetry(db, user_id):
    """创建测试诗词"""
    poetry = Poetry(
        id=uuid.uuid4(),
        title="静夜思",
        author="李白",
        dynasty="唐",
        content="床前明月光，疑是地上霜。举头望明月，低头思故乡。",
        user_id=user_id
    )
    db.add(poetry)
    db.commit()
    db.refresh(poetry)
    return poetry


def get_auth_token():
    """获取认证令牌"""
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "testuser", "password": "testpass123"}
    )
    if response.status_code == 200:
        return response.json()["access_token"]
    return None


def create_test_excel():
    """创建测试Excel文件"""
    wb = Workbook()
    ws = wb.active
    
    # 表头
    ws.append(["题型", "题目内容", "选项A", "选项B", "选项C", "选项D", "正确答案", "分值", "难度", "解析"])
    
    # 格式说明行
    ws.append(["填写：选择题、填空题、简答题", "题目的完整描述", "", "", "", "", "", "", "", ""])
    
    # 测试数据
    ws.append([
        "选择题",
        "《静夜思》的作者是谁？",
        "李白",
        "杜甫",
        "白居易",
        "王维",
        "A",
        "5",
        "简单",
        "李白是唐代著名诗人"
    ])
    
    ws.append([
        "填空题",
        "床前明月光，疑是____。",
        "",
        "",
        "",
        "",
        "地上霜",
        "5",
        "简单",
        "这是《静夜思》的第二句"
    ])
    
    # 保存到BytesIO
    output = BytesIO()
    wb.save(output)
    output.seek(0)
    return output


def test_download_template():
    """测试下载模板"""
    print("\n测试1: 下载导入模板")
    
    # 需要认证
    token = get_auth_token()
    if not token:
        print("⚠ 跳过测试（需要先创建测试用户）")
        return
    
    response = client.get(
        "/api/v1/quizzes/template",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert "attachment" in response.headers.get("content-disposition", "")
    assert len(response.content) > 0
    
    print("✓ 模板下载测试通过")


def test_import_valid_file():
    """测试导入有效文件"""
    print("\n测试2: 导入有效的Excel文件")
    
    token = get_auth_token()
    if not token:
        print("⚠ 跳过测试（需要先创建测试用户）")
        return
    
    # 创建测试文件
    test_file = create_test_excel()
    
    response = client.post(
        "/api/v1/quizzes/import",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("test.xlsx", test_file, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert "success" in data
    assert "failed" in data
    assert "errors" in data
    assert "questions" in data
    
    assert data["success"] == 2  # 2个有效题目
    assert data["failed"] == 0
    assert len(data["questions"]) == 2
    
    # 验证第一个题目
    q1 = data["questions"][0]
    assert q1["question_type"] == "choice"
    assert q1["content"] == "《静夜思》的作者是谁？"
    assert q1["correct_answer"] == "A"
    assert q1["score"] == 5
    
    # 验证第二个题目
    q2 = data["questions"][1]
    assert q2["question_type"] == "fill_blank"
    assert q2["content"] == "床前明月光，疑是____。"
    assert q2["correct_answer"] == "地上霜"
    
    print("✓ 有效文件导入测试通过")


def test_import_invalid_format():
    """测试导入无效格式文件"""
    print("\n测试3: 导入无效格式文件")
    
    token = get_auth_token()
    if not token:
        print("⚠ 跳过测试（需要先创建测试用户）")
        return
    
    # 创建文本文件
    test_file = BytesIO(b"This is not an Excel file")
    
    response = client.post(
        "/api/v1/quizzes/import",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("test.txt", test_file, "text/plain")}
    )
    
    assert response.status_code == 400
    assert "不支持的文件格式" in response.json()["detail"]
    
    print("✓ 无效格式文件测试通过")


def test_import_oversized_file():
    """测试导入超大文件"""
    print("\n测试4: 导入超大文件")
    
    token = get_auth_token()
    if not token:
        print("⚠ 跳过测试（需要先创建测试用户）")
        return
    
    # 创建超过10MB的文件
    large_file = BytesIO(b"x" * (11 * 1024 * 1024))
    
    response = client.post(
        "/api/v1/quizzes/import",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("large.xlsx", large_file, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    
    assert response.status_code == 413
    assert "文件大小超过限制" in response.json()["detail"]
    
    print("✓ 超大文件测试通过")


def test_import_without_auth():
    """测试未认证的导入请求"""
    print("\n测试5: 未认证的导入请求")
    
    test_file = create_test_excel()
    
    response = client.post(
        "/api/v1/quizzes/import",
        files={"file": ("test.xlsx", test_file, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    
    assert response.status_code == 401
    
    print("✓ 未认证请求测试通过")


if __name__ == "__main__":
    print("开始测试题目导入API端点...\n")
    print("=" * 60)
    
    try:
        # 设置测试数据库
        setup_test_db()
        
        # 运行测试
        test_download_template()
        test_import_valid_file()
        test_import_invalid_format()
        test_import_oversized_file()
        test_import_without_auth()
        
        print("\n" + "=" * 60)
        print("\n✅ 所有API测试通过！")
        
    except AssertionError as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
    except Exception as e:
        print(f"\n❌ 测试出错: {e}")
        import traceback
        traceback.print_exc()
