"""
诗词图像生成API集成测试
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import uuid
from unittest.mock import patch, Mock
import json

from main import app
from database import get_db, Base
from models import (
    User, Poetry, PoetryImage, ImageGenerationTask, APIKey,
    UserRole, TaskStatus, ServiceProvider, FunctionType,
    ImageGenerationType, ImageStyle, ImageSize, ImageQuality,
    RegenerationMode, RefinementType
)
from auth import create_access_token
from encryption_service import EncryptionService

# 测试数据库配置
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_poetry_images_api.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, 
    connect_args={"check_same_thread": False},
    module=sqlite3
)

# 为SQLite添加UUID支持
import sqlite3
from sqlalchemy.types import TypeDecorator, CHAR
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID

class GUID(TypeDecorator):
    """Platform-independent GUID type.
    Uses PostgreSQL's UUID type, otherwise uses CHAR(32), storing as stringified hex values.
    """
    impl = CHAR
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == 'postgresql':
            return dialect.type_descriptor(PostgresUUID())
        else:
            return dialect.type_descriptor(CHAR(32))

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        elif dialect.name == 'postgresql':
            return str(value)
        else:
            if not isinstance(value, uuid.UUID):
                return "%.32x" % uuid.UUID(value).int
            else:
                return "%.32x" % value.int

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        else:
            if not isinstance(value, uuid.UUID):
                return uuid.UUID(value)
            else:
                return value

# 替换模型中的UUID类型
import models
original_uuid = models.UUID
models.UUID = GUID
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """覆盖数据库依赖"""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="module")
def test_db():
    """创建测试数据库"""
    Base.metadata.create_all(bind=engine)
    yield TestingSessionLocal()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="module")
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture
def test_user(test_db):
    """创建测试用户"""
    user = User(
        id=uuid.uuid4(),
        username="testuser",
        email="test@example.com",
        password_hash="hashed_password",
        role=UserRole.TEACHER
    )
    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)
    return user


@pytest.fixture
def test_student(test_db):
    """创建测试学生用户"""
    user = User(
        id=uuid.uuid4(),
        username="teststudent",
        email="student@example.com",
        password_hash="hashed_password",
        role=UserRole.STUDENT
    )
    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)
    return user


@pytest.fixture
def test_poetry(test_db, test_user):
    """创建测试诗词"""
    poetry = Poetry(
        id=uuid.uuid4(),
        title="静夜思",
        author="李白",
        dynasty="唐",
        content="床前明月光，疑是地上霜。举头望明月，低头思故乡。",
        creator_id=test_user.id
    )
    test_db.add(poetry)
    test_db.commit()
    test_db.refresh(poetry)
    return poetry


@pytest.fixture
def test_api_key(test_db, test_user):
    """创建测试API密钥"""
    encryption_service = EncryptionService()
    encrypted_key = encryption_service.encrypt("test_api_key")
    
    api_key = APIKey(
        id=uuid.uuid4(),
        user_id=test_user.id,
        provider=ServiceProvider.MODELSCOPE,
        function_type=FunctionType.IMAGE_GENERATION,
        encrypted_key=encrypted_key,
        name="Test Image Generation Key",
        is_active=True
    )
    test_db.add(api_key)
    test_db.commit()
    test_db.refresh(api_key)
    return api_key


@pytest.fixture
def test_image(test_db, test_user, test_poetry):
    """创建测试图像"""
    image = PoetryImage(
        id=uuid.uuid4(),
        poetry_id=test_poetry.id,
        user_id=test_user.id,
        image_url="https://example.com/test_image.jpg",
        generation_type=ImageGenerationType.TEACHER_TEACHING,
        prompt="A beautiful moonlit night scene",
        style=ImageStyle.INK_WASH,
        size=ImageSize.SQUARE,
        quality=ImageQuality.STANDARD,
        provider=ServiceProvider.MODELSCOPE,
        version=1
    )
    test_db.add(image)
    test_db.commit()
    test_db.refresh(image)
    return image


@pytest.fixture
def auth_headers(test_user):
    """创建认证头"""
    token = create_access_token(data={"sub": test_user.username})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def student_auth_headers(test_student):
    """创建学生认证头"""
    token = create_access_token(data={"sub": test_student.username})
    return {"Authorization": f"Bearer {token}"}


class TestImageGenerationAPI:
    """图像生成API测试"""
    
    @patch('image_generation_service.ImageGenerationService.create_generation_task')
    def test_generate_image_success(self, mock_create_task, client, auth_headers, test_poetry, test_api_key):
        """测试成功生成图像"""
        # 模拟任务创建
        mock_task = Mock()
        mock_task.id = uuid.uuid4()
        mock_task.status.value = "pending"
        mock_create_task.return_value = mock_task
        
        request_data = {
            "poetry_id": str(test_poetry.id),
            "generation_type": "teacher_teaching",
            "user_description": "强调月光的清冷感",
            "knowledge_points": ["意象:月", "情感:思乡"],
            "style": "ink_wash",
            "size": "1024x1024",
            "quality": "standard",
            "provider": "modelscope"
        }
        
        response = client.post(
            "/api/v1/poetry-images/generate",
            json=request_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "task_id" in data
        assert data["status"] == "pending"
        assert data["message"] == "图像生成任务已创建"
    
    def test_generate_image_invalid_poetry(self, client, auth_headers):
        """测试无效诗词ID"""
        request_data = {
            "poetry_id": str(uuid.uuid4()),
            "generation_type": "teacher_teaching",
            "style": "ink_wash"
        }
        
        response = client.post(
            "/api/v1/poetry-images/generate",
            json=request_data,
            headers=auth_headers
        )
        
        assert response.status_code == 400
    
    def test_generate_image_no_api_key(self, client, auth_headers, test_poetry):
        """测试没有API密钥"""
        request_data = {
            "poetry_id": str(test_poetry.id),
            "generation_type": "teacher_teaching",
            "style": "ink_wash"
        }
        
        # 不创建API密钥，应该失败
        response = client.post(
            "/api/v1/poetry-images/generate",
            json=request_data,
            headers=auth_headers
        )
        
        assert response.status_code == 400
    
    def test_generate_image_unauthorized(self, client, test_poetry):
        """测试未认证访问"""
        request_data = {
            "poetry_id": str(test_poetry.id),
            "generation_type": "teacher_teaching",
            "style": "ink_wash"
        }
        
        response = client.post(
            "/api/v1/poetry-images/generate",
            json=request_data
        )
        
        assert response.status_code == 401


class TestImageQueryAPI:
    """图像查询API测试"""
    
    def test_get_images_list(self, client, auth_headers, test_image):
        """测试获取图像列表"""
        response = client.get(
            "/api/v1/poetry-images",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "images" in data
        assert "total" in data
        assert "page" in data
        assert "page_size" in data
        assert len(data["images"]) >= 1
    
    def test_get_images_with_filters(self, client, auth_headers, test_image):
        """测试带筛选条件的图像列表"""
        response = client.get(
            f"/api/v1/poetry-images?poetry_id={test_image.poetry_id}&generation_type=teacher_teaching",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["images"]) >= 1
    
    def test_get_image_detail(self, client, auth_headers, test_image):
        """测试获取图像详情"""
        response = client.get(
            f"/api/v1/poetry-images/{test_image.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(test_image.id)
        assert data["image_url"] == test_image.image_url
        assert data["generation_type"] == test_image.generation_type.value
    
    def test_get_image_not_found(self, client, auth_headers):
        """测试获取不存在的图像"""
        response = client.get(
            f"/api/v1/poetry-images/{uuid.uuid4()}",
            headers=auth_headers
        )
        
        assert response.status_code == 404
    
    def test_get_image_versions(self, client, auth_headers, test_image):
        """测试获取图像版本历史"""
        response = client.get(
            f"/api/v1/poetry-images/{test_image.id}/versions",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1


class TestImageRegenerationAPI:
    """图像再生成API测试"""
    
    @patch('image_generation_service.ImageGenerationService.regenerate_image')
    def test_regenerate_image_success(self, mock_regenerate, client, auth_headers, test_image):
        """测试成功再生成图像"""
        # 模拟任务创建
        mock_task = Mock()
        mock_task.id = uuid.uuid4()
        mock_task.status.value = "pending"
        mock_regenerate.return_value = mock_task
        
        request_data = {
            "adjustment_instruction": "增加色彩饱和度",
            "regeneration_mode": "full",
            "style": "gongbi"
        }
        
        response = client.post(
            f"/api/v1/poetry-images/{test_image.id}/regenerate",
            json=request_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "task_id" in data
        assert data["status"] == "pending"
    
    @patch('image_generation_service.ImageGenerationService.refine_image')
    def test_refine_image_success(self, mock_refine, client, auth_headers, test_image):
        """测试成功微调图像"""
        # 模拟任务创建
        mock_task = Mock()
        mock_task.id = uuid.uuid4()
        mock_task.status.value = "pending"
        mock_refine.return_value = mock_task
        
        request_data = {
            "refinement_type": "adjust_color",
            "refinement_instruction": "让月光更明亮一些",
            "strength": 0.7
        }
        
        response = client.post(
            f"/api/v1/poetry-images/{test_image.id}/refine",
            json=request_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "task_id" in data
        assert data["status"] == "pending"
    
    @patch('image_generation_service.ImageGenerationService.inpaint_image')
    def test_inpaint_image_success(self, mock_inpaint, client, auth_headers, test_image):
        """测试成功局部重绘图像"""
        # 模拟任务创建
        mock_task = Mock()
        mock_task.id = uuid.uuid4()
        mock_task.status.value = "pending"
        mock_inpaint.return_value = mock_task
        
        request_data = {
            "mask_data": "base64_encoded_mask_data",
            "inpaint_instruction": "将这个区域的山改为更高耸的山峰",
            "mask_coordinates": {"x": 100, "y": 150, "width": 300, "height": 200}
        }
        
        response = client.post(
            f"/api/v1/poetry-images/{test_image.id}/inpaint",
            json=request_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "task_id" in data
        assert data["status"] == "pending"


class TestImageManagementAPI:
    """图像管理API测试"""
    
    def test_update_image_metadata(self, client, auth_headers, test_image):
        """测试更新图像元数据"""
        request_data = {
            "user_description": "更新后的创作说明",
            "knowledge_points": ["意象:月", "情感:思乡", "背景:唐代"],
            "is_public": True
        }
        
        response = client.patch(
            f"/api/v1/poetry-images/{test_image.id}",
            json=request_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["user_description"] == "更新后的创作说明"
        assert data["is_public"] == True
    
    def test_delete_image(self, client, auth_headers, test_image):
        """测试删除图像"""
        response = client.delete(
            f"/api/v1/poetry-images/{test_image.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "成功删除" in data["message"]
    
    def test_batch_delete_images(self, client, auth_headers, test_db, test_user, test_poetry):
        """测试批量删除图像"""
        # 创建多个测试图像
        images = []
        for i in range(3):
            image = PoetryImage(
                id=uuid.uuid4(),
                poetry_id=test_poetry.id,
                user_id=test_user.id,
                image_url=f"https://example.com/test_image_{i}.jpg",
                generation_type=ImageGenerationType.TEACHER_TEACHING,
                prompt=f"Test prompt {i}",
                style=ImageStyle.INK_WASH,
                size=ImageSize.SQUARE,
                quality=ImageQuality.STANDARD,
                provider=ServiceProvider.MODELSCOPE,
                version=1
            )
            test_db.add(image)
            images.append(image)
        
        test_db.commit()
        
        request_data = {
            "image_ids": [str(img.id) for img in images],
            "delete_versions": False
        }
        
        response = client.post(
            "/api/v1/poetry-images/batch-delete",
            json=request_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "成功删除" in data["message"]


class TestTaskStatusAPI:
    """任务状态查询API测试"""
    
    def test_get_task_status(self, client, auth_headers, test_db, test_user, test_poetry):
        """测试查询任务状态"""
        # 创建测试任务
        task = ImageGenerationTask(
            id=uuid.uuid4(),
            user_id=test_user.id,
            poetry_id=test_poetry.id,
            celery_task_id="test_celery_task_id",
            status=TaskStatus.COMPLETED,
            generation_type=ImageGenerationType.TEACHER_TEACHING,
            prompt="Test prompt",
            style=ImageStyle.INK_WASH,
            size=ImageSize.SQUARE,
            quality=ImageQuality.STANDARD,
            provider=ServiceProvider.MODELSCOPE
        )
        test_db.add(task)
        test_db.commit()
        test_db.refresh(task)
        
        response = client.get(
            f"/api/v1/poetry-images/tasks/{task.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["task_id"] == str(task.id)
        assert data["status"] == "completed"
        assert data["progress"] == 100
    
    def test_get_task_status_not_found(self, client, auth_headers):
        """测试查询不存在的任务"""
        response = client.get(
            f"/api/v1/poetry-images/tasks/{uuid.uuid4()}",
            headers=auth_headers
        )
        
        assert response.status_code == 404


class TestPermissionControl:
    """权限控制测试"""
    
    def test_student_cannot_access_other_user_images(self, client, student_auth_headers, test_image):
        """测试学生不能访问其他用户的图像"""
        response = client.get(
            f"/api/v1/poetry-images/{test_image.id}",
            headers=student_auth_headers
        )
        
        assert response.status_code == 404
    
    def test_user_cannot_update_other_user_images(self, client, student_auth_headers, test_image):
        """测试用户不能更新其他用户的图像"""
        request_data = {
            "user_description": "恶意更新"
        }
        
        response = client.patch(
            f"/api/v1/poetry-images/{test_image.id}",
            json=request_data,
            headers=student_auth_headers
        )
        
        assert response.status_code == 404
    
    def test_user_cannot_delete_other_user_images(self, client, student_auth_headers, test_image):
        """测试用户不能删除其他用户的图像"""
        response = client.delete(
            f"/api/v1/poetry-images/{test_image.id}",
            headers=student_auth_headers
        )
        
        assert response.status_code == 404


if __name__ == "__main__":
    pytest.main([__file__, "-v"])