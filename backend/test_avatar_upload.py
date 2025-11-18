"""
头像上传功能测试
"""
import pytest
from fastapi.testclient import TestClient
from io import BytesIO
from PIL import Image
import os
from pathlib import Path

from main import app
from database import get_db, Base, engine
from models import User, UserRole
from auth import hash_password, create_access_token


# 创建测试客户端
client = TestClient(app)


@pytest.fixture(scope="module")
def test_db():
    """创建测试数据库"""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def test_user(test_db):
    """创建测试用户"""
    db = next(get_db())
    
    # 创建测试用户
    user = User(
        username="test_avatar_user",
        email="avatar@test.com",
        password_hash=hash_password("password123"),
        role=UserRole.TEACHER
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # 生成访问令牌
    token = create_access_token({"sub": str(user.id), "role": user.role.value})
    
    yield {"user": user, "token": token}
    
    # 清理
    db.delete(user)
    db.commit()
    db.close()


def create_test_image(format='JPEG', size=(300, 300), color='red'):
    """创建测试图片"""
    image = Image.new('RGB', size, color)
    buffer = BytesIO()
    image.save(buffer, format=format)
    buffer.seek(0)
    return buffer


@pytest.mark.integration
class TestAvatarUpload:
    """头像上传测试"""
    
    def test_upload_avatar_success(self, test_user):
        """测试成功上传头像"""
        # 创建测试图片
        image_buffer = create_test_image()
        
        # 上传头像
        response = client.post(
            "/api/v1/auth/avatar",
            files={"file": ("test.jpg", image_buffer, "image/jpeg")},
            headers={"Authorization": f"Bearer {test_user['token']}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "avatar_url" in data
        assert data["avatar_url"].startswith("/uploads/avatars/")
        assert "message" in data
        
        # 验证文件是否存在
        filename = data["avatar_url"].split('/')[-1]
        file_path = Path("uploads/avatars") / filename
        assert file_path.exists()
        
        # 验证图片尺寸
        with Image.open(file_path) as img:
            assert img.size == (200, 200)
        
        # 清理测试文件
        if file_path.exists():
            file_path.unlink()
    
    def test_upload_avatar_invalid_format(self, test_user):
        """测试上传不支持的格式"""
        # 创建文本文件
        text_buffer = BytesIO(b"This is not an image")
        
        response = client.post(
            "/api/v1/auth/avatar",
            files={"file": ("test.txt", text_buffer, "text/plain")},
            headers={"Authorization": f"Bearer {test_user['token']}"}
        )
        
        assert response.status_code == 400
        assert "不支持的文件格式" in response.json()["detail"]
    
    def test_upload_avatar_too_large(self, test_user):
        """测试上传过大的文件"""
        # 创建一个大于5MB的文件
        large_buffer = BytesIO(b"x" * (6 * 1024 * 1024))
        
        response = client.post(
            "/api/v1/auth/avatar",
            files={"file": ("large.jpg", large_buffer, "image/jpeg")},
            headers={"Authorization": f"Bearer {test_user['token']}"}
        )
        
        assert response.status_code == 413
        assert "文件过大" in response.json()["detail"]
    
    def test_upload_avatar_unauthorized(self):
        """测试未授权上传"""
        image_buffer = create_test_image()
        
        response = client.post(
            "/api/v1/auth/avatar",
            files={"file": ("test.jpg", image_buffer, "image/jpeg")}
        )
        
        assert response.status_code == 403
    
    def test_delete_avatar_success(self, test_user):
        """测试成功删除头像"""
        # 先上传头像
        image_buffer = create_test_image()
        upload_response = client.post(
            "/api/v1/auth/avatar",
            files={"file": ("test.jpg", image_buffer, "image/jpeg")},
            headers={"Authorization": f"Bearer {test_user['token']}"}
        )
        
        assert upload_response.status_code == 200
        avatar_url = upload_response.json()["avatar_url"]
        filename = avatar_url.split('/')[-1]
        file_path = Path("uploads/avatars") / filename
        
        # 删除头像
        delete_response = client.delete(
            "/api/v1/auth/avatar",
            headers={"Authorization": f"Bearer {test_user['token']}"}
        )
        
        assert delete_response.status_code == 200
        assert "头像删除成功" in delete_response.json()["message"]
        
        # 验证文件已删除
        assert not file_path.exists()
    
    def test_delete_avatar_not_found(self, test_user):
        """测试删除不存在的头像"""
        response = client.delete(
            "/api/v1/auth/avatar",
            headers={"Authorization": f"Bearer {test_user['token']}"}
        )
        
        assert response.status_code == 404
        assert "没有设置头像" in response.json()["detail"]
    
    def test_avatar_aspect_ratio_handling(self, test_user):
        """测试不同纵横比的图片处理"""
        # 测试宽图片
        wide_image = create_test_image(size=(400, 200))
        response = client.post(
            "/api/v1/auth/avatar",
            files={"file": ("wide.jpg", wide_image, "image/jpeg")},
            headers={"Authorization": f"Bearer {test_user['token']}"}
        )
        
        assert response.status_code == 200
        filename = response.json()["avatar_url"].split('/')[-1]
        file_path = Path("uploads/avatars") / filename
        
        # 验证图片是正方形
        with Image.open(file_path) as img:
            assert img.size == (200, 200)
        
        # 清理
        if file_path.exists():
            file_path.unlink()
        
        # 测试高图片
        tall_image = create_test_image(size=(200, 400))
        response = client.post(
            "/api/v1/auth/avatar",
            files={"file": ("tall.jpg", tall_image, "image/jpeg")},
            headers={"Authorization": f"Bearer {test_user['token']}"}
        )
        
        assert response.status_code == 200
        filename = response.json()["avatar_url"].split('/')[-1]
        file_path = Path("uploads/avatars") / filename
        
        # 验证图片是正方形
        with Image.open(file_path) as img:
            assert img.size == (200, 200)
        
        # 清理
        if file_path.exists():
            file_path.unlink()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
