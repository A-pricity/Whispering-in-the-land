"""
图像生成服务测试
"""
import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from uuid import uuid4
from datetime import datetime

from image_generation_service import ImageGenerationService
from models import (
    PoetryImage, ImageGenerationTask, Poetry, User, APIKey, Class,
    ImageGenerationType, ImageStyle, ImageSize, ImageQuality,
    ServiceProvider, FunctionType, UserRole, TaskStatus
)


@pytest.mark.unit
@pytest.mark.ai
class TestImageGenerationService:
    """图像生成服务测试"""
    
    @pytest.fixture
    def mock_db_session(self):
        """模拟数据库会话"""
        return MagicMock()
    
    @pytest.fixture
    def service(self, mock_db_session):
        """创建服务实例"""
        return ImageGenerationService(mock_db_session)
    
    @pytest.fixture
    def mock_poetry(self):
        """模拟诗词对象"""
        poetry = MagicMock(spec=Poetry)
        poetry.id = uuid4()
        poetry.title = "静夜思"
        poetry.author = "李白"
        poetry.dynasty = "唐"
        poetry.content = "床前明月光，疑是地上霜。举头望明月，低头思故乡。"
        return poetry
    
    @pytest.fixture
    def mock_user(self):
        """模拟用户对象"""
        user = MagicMock(spec=User)
        user.id = uuid4()
        user.username = "test_user"
        user.role = UserRole.TEACHER
        return user
    
    @pytest.fixture
    def mock_api_key(self):
        """模拟API密钥对象"""
        api_key = MagicMock(spec=APIKey)
        api_key.id = uuid4()
        api_key.provider = ServiceProvider.MODELSCOPE
        api_key.function_type = FunctionType.IMAGE_GENERATION
        api_key.is_active = True
        api_key.encrypted_key = "encrypted_test_key"
        return api_key
    
    @pytest.fixture
    def mock_class(self, mock_user):
        """模拟班级对象"""
        class_obj = MagicMock(spec=Class)
        class_obj.id = uuid4()
        class_obj.name = "测试班级"
        class_obj.teacher_id = mock_user.id
        class_obj.description = "这是一个测试班级"
        return class_obj
    
    @pytest.fixture
    def mock_image(self, mock_user, mock_poetry):
        """模拟图像对象"""
        image = MagicMock(spec=PoetryImage)
        image.id = uuid4()
        image.user_id = mock_user.id
        image.poetry_id = mock_poetry.id
        image.image_url = "https://example.com/image.jpg"
        image.generation_type = ImageGenerationType.TEACHER_TEACHING
        image.is_shared_to_class = False
        image.class_id = None
        image.user_description = "原始描述"
        return image
    
    def test_initialization(self, mock_db_session):
        """测试服务初始化"""
        service = ImageGenerationService(mock_db_session)
        assert service.db == mock_db_session
        assert service.prompt_builder is not None
        assert service.encryption_service is not None
    
    @patch('image_generation_service.generate_poetry_image_task')
    async def test_create_generation_task_success(
        self, 
        mock_task,
        service, 
        mock_poetry, 
        mock_user, 
        mock_api_key
    ):
        """测试成功创建图像生成任务"""
        # 模拟数据库查询
        service.db.query.return_value.filter.return_value.first.side_effect = [
            mock_poetry,  # 诗词查询
            mock_user,    # 用户查询
            mock_api_key  # API密钥查询
        ]
        
        # 模拟提示词构建器
        service.prompt_builder.build_prompt.return_value = {
            "prompt": "测试提示词",
            "analysis": {"imagery_elements": ["月", "霜"]},
            "imagery_elements": ["月", "霜"],
            "emotion": "思乡",
            "scene_description": "月夜思乡场景"
        }
        
        # 模拟Celery任务
        mock_celery_task = MagicMock()
        mock_celery_task.id = "test_task_id"
        mock_task.delay.return_value = mock_celery_task
        
        # 模拟数据库操作
        service.db.add = MagicMock()
        service.db.commit = MagicMock()
        service.db.refresh = MagicMock()
        
        # 执行测试
        result = await service.create_generation_task(
            user_id=mock_user.id,
            poetry_id=mock_poetry.id,
            generation_type=ImageGenerationType.TEACHER_TEACHING,
            user_description="强调月光的清冷感",
            style=ImageStyle.INK_WASH,
            size=ImageSize.SQUARE,
            quality=ImageQuality.HD
        )
        
        # 验证结果
        assert isinstance(result, ImageGenerationTask)
        assert result.user_id == mock_user.id
        assert result.poetry_id == mock_poetry.id
        assert result.generation_type == ImageGenerationType.TEACHER_TEACHING
        assert result.celery_task_id == "test_task_id"
        assert result.status == TaskStatus.PENDING
        
        # 验证调用
        service.prompt_builder.build_prompt.assert_called_once()
        mock_task.delay.assert_called_once()
        service.db.add.assert_called_once()
        service.db.commit.assert_called_once()
    
    async def test_create_generation_task_poetry_not_found(self, service, mock_user):
        """测试诗词不存在的情况"""
        # 模拟诗词不存在
        service.db.query.return_value.filter.return_value.first.return_value = None
        
        with pytest.raises(ValueError, match="Poetry with id .* not found"):
            await service.create_generation_task(
                user_id=mock_user.id,
                poetry_id=uuid4(),
                generation_type=ImageGenerationType.TEACHER_TEACHING
            )
    
    async def test_create_generation_task_no_api_key(
        self, 
        service, 
        mock_poetry, 
        mock_user
    ):
        """测试没有API密钥的情况"""
        # 模拟数据库查询
        service.db.query.return_value.filter.return_value.first.side_effect = [
            mock_poetry,  # 诗词存在
            mock_user,    # 用户存在
            None          # 没有API密钥
        ]
        
        with pytest.raises(ValueError, match="No active .* API key found"):
            await service.create_generation_task(
                user_id=mock_user.id,
                poetry_id=mock_poetry.id,
                generation_type=ImageGenerationType.TEACHER_TEACHING
            )
    
    def test_get_user_images_basic(self, service, mock_user):
        """测试获取用户图像列表"""
        # 模拟图像数据
        mock_images = [MagicMock(spec=PoetryImage) for _ in range(3)]
        
        # 模拟数据库查询
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.count.return_value = 3
        mock_query.order_by.return_value = mock_query
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = mock_images
        
        service.db.query.return_value = mock_query
        
        # 执行测试
        images, total = service.get_user_images(
            user_id=mock_user.id,
            page=1,
            page_size=20
        )
        
        # 验证结果
        assert images == mock_images
        assert total == 3
        assert mock_query.filter.called
        assert mock_query.count.called
        assert mock_query.all.called
    
    def test_get_user_images_with_filters(self, service, mock_user, mock_poetry):
        """测试带筛选条件的图像列表查询"""
        # 模拟数据库查询
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.count.return_value = 1
        mock_query.order_by.return_value = mock_query
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = []
        
        service.db.query.return_value = mock_query
        
        # 执行测试
        filters = {
            'poetry_id': mock_poetry.id,
            'generation_type': ImageGenerationType.TEACHER_TEACHING.value,
            'style': ImageStyle.INK_WASH.value
        }
        
        images, total = service.get_user_images(
            user_id=mock_user.id,
            filters=filters,
            page=1,
            page_size=10
        )
        
        # 验证筛选条件被应用
        assert mock_query.filter.call_count >= 4  # 用户ID + 3个筛选条件
    
    def test_get_image_by_id_success(self, service, mock_user):
        """测试成功获取图像详情"""
        image_id = uuid4()
        mock_image = MagicMock(spec=PoetryImage)
        mock_image.id = image_id
        
        # 模拟数据库查询
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.first.return_value = mock_image
        
        service.db.query.return_value = mock_query
        
        # 执行测试
        result = service.get_image_by_id(image_id, mock_user.id)
        
        # 验证结果
        assert result == mock_image
        assert mock_query.filter.called
        assert mock_query.first.called
    
    def test_get_image_by_id_not_found(self, service, mock_user):
        """测试图像不存在的情况"""
        image_id = uuid4()
        
        # 模拟数据库查询返回None
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.first.return_value = None
        
        service.db.query.return_value = mock_query
        
        # 执行测试
        result = service.get_image_by_id(image_id, mock_user.id)
        
        # 验证结果
        assert result is None
    
    def test_update_image_success(self, service, mock_user):
        """测试成功更新图像元数据"""
        image_id = uuid4()
        mock_image = MagicMock(spec=PoetryImage)
        mock_image.id = image_id
        mock_image.user_id = mock_user.id
        
        # 模拟数据库查询
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.first.return_value = mock_image
        
        service.db.query.return_value = mock_query
        service.db.commit = MagicMock()
        service.db.refresh = MagicMock()
        
        # 执行测试
        update_data = {
            'user_description': '更新后的描述',
            'is_shared_to_class': True
        }
        
        result = service.update_image(image_id, mock_user.id, update_data)
        
        # 验证结果
        assert result == mock_image
        assert mock_image.user_description == '更新后的描述'
        assert mock_image.is_shared_to_class == True
        assert service.db.commit.called
        assert service.db.refresh.called
    
    def test_update_image_not_found(self, service, mock_user):
        """测试更新不存在的图像"""
        image_id = uuid4()
        
        # 模拟数据库查询返回None
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.first.return_value = None
        
        service.db.query.return_value = mock_query
        
        # 执行测试
        with pytest.raises(ValueError, match="Image .* not found or access denied"):
            service.update_image(image_id, mock_user.id, {'user_description': '测试'})
    
    def test_delete_image_success(self, service, mock_user):
        """测试成功删除图像"""
        image_id = uuid4()
        mock_image = MagicMock(spec=PoetryImage)
        mock_image.id = image_id
        mock_image.user_id = mock_user.id
        mock_image.parent_image_id = None  # 根图像
        
        # 模拟数据库查询
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.first.return_value = mock_image
        
        service.db.query.return_value = mock_query
        service.db.delete = MagicMock()
        service.db.commit = MagicMock()
        
        # 执行测试
        deleted_count = service.delete_image(image_id, mock_user.id)
        
        # 验证结果
        assert deleted_count == 1
        assert service.db.delete.called
        assert service.db.commit.called
    
    def test_delete_image_not_found(self, service, mock_user):
        """测试删除不存在的图像"""
        image_id = uuid4()
        
        # 模拟数据库查询返回None
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.first.return_value = None
        
        service.db.query.return_value = mock_query
        
        # 执行测试
        with pytest.raises(ValueError, match="Image .* not found or access denied"):
            service.delete_image(image_id, mock_user.id)
    
    def test_batch_delete_images_mixed_results(self, service, mock_user):
        """测试批量删除图像（部分成功部分失败）"""
        image_ids = [uuid4(), uuid4(), uuid4()]
        
        # 模拟部分成功部分失败
        def mock_delete_image(image_id, user_id, delete_versions=False):
            if image_id == image_ids[1]:  # 第二个图像删除失败
                raise ValueError("Image not found")
            return 1
        
        service.delete_image = MagicMock(side_effect=mock_delete_image)
        
        # 执行测试
        deleted_count, failed_ids = service.batch_delete_images(
            image_ids, mock_user.id
        )
        
        # 验证结果
        assert deleted_count == 2  # 成功删除2个
        assert len(failed_ids) == 1  # 失败1个
        assert image_ids[1] in failed_ids
    
    def test_get_user_preferred_image_provider_with_key(self, service, mock_user, mock_api_key):
        """测试获取用户首选服务商（有API密钥）"""
        # 模拟数据库查询返回API密钥
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.first.return_value = mock_api_key
        
        service.db.query.return_value = mock_query
        
        # 执行测试
        provider = service._get_user_preferred_image_provider(mock_user.id)
        
        # 验证结果
        assert provider == ServiceProvider.MODELSCOPE
    
    def test_get_user_preferred_image_provider_no_key(self, service, mock_user):
        """测试获取用户首选服务商（无API密钥，使用默认）"""
        # 模拟数据库查询返回None
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.first.return_value = None
        
        service.db.query.return_value = mock_query
        
        # 执行测试
        provider = service._get_user_preferred_image_provider(mock_user.id)
        
        # 验证结果（默认使用魔搭）
        assert provider == ServiceProvider.MODELSCOPE
    
    def test_get_image_versions_success(self, service, mock_user):
        """测试成功获取图像版本列表"""
        image_id = uuid4()
        root_image_id = uuid4()
        
        # 创建模拟图像版本
        root_image = MagicMock(spec=PoetryImage)
        root_image.id = root_image_id
        root_image.parent_image_id = None
        root_image.version = 1
        
        child_image = MagicMock(spec=PoetryImage)
        child_image.id = image_id
        child_image.parent_image_id = root_image_id
        child_image.version = 2
        
        # 模拟get_image_by_id返回子图像
        service.get_image_by_id = MagicMock(return_value=child_image)
        
        # 模拟数据库查询
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        
        # 第一次查询返回根图像，第二次查询返回子图像列表
        mock_query.first.side_effect = [root_image, None]  # 找到根图像，然后没有更多父级
        mock_query.all.return_value = [child_image]  # 子图像列表
        
        service.db.query.return_value = mock_query
        
        # 模拟_collect_image_versions方法
        def mock_collect_versions(image, versions):
            versions.append(image)
            if image.id == root_image_id:
                versions.append(child_image)
        
        service._collect_image_versions = MagicMock(side_effect=mock_collect_versions)
        
        # 执行测试
        versions = service.get_image_versions(image_id, mock_user.id)
        
        # 验证结果
        assert len(versions) == 2
        assert root_image in versions
        assert child_image in versions
        service.get_image_by_id.assert_called_once_with(image_id, mock_user.id)
    
    def test_get_image_versions_image_not_found(self, service, mock_user):
        """测试图像不存在时获取版本列表"""
        image_id = uuid4()
        
        # 模拟get_image_by_id返回None
        service.get_image_by_id = MagicMock(return_value=None)
        
        # 执行测试
        versions = service.get_image_versions(image_id, mock_user.id)
        
        # 验证结果
        assert versions == []
        service.get_image_by_id.assert_called_once_with(image_id, mock_user.id)
    
    def test_share_image_to_class_success(self, service, mock_user, mock_class, mock_image):
        """测试成功分享图像到班级"""
        # 设置用户为教师
        mock_user.role = UserRole.TEACHER
        
        # 模拟数据库查询
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.first.side_effect = [
            mock_user,    # 用户查询
            mock_class,   # 班级查询
            mock_image    # 图像查询
        ]
        
        service.db.query.return_value = mock_query
        service.db.commit = MagicMock()
        service.db.refresh = MagicMock()
        
        # 执行测试
        result = service.share_image_to_class(
            image_id=mock_image.id,
            user_id=mock_user.id,
            class_id=mock_class.id,
            description="分享给学生的教学图像"
        )
        
        # 验证结果
        assert result == mock_image
        assert mock_image.is_shared_to_class == True
        assert mock_image.class_id == mock_class.id
        assert mock_image.user_description == "分享给学生的教学图像"
        assert service.db.commit.called
        assert service.db.refresh.called
    
    def test_share_image_to_class_user_not_teacher(self, service, mock_user, mock_class, mock_image):
        """测试非教师用户分享图像失败"""
        # 设置用户为学生
        mock_user.role = UserRole.STUDENT
        
        # 模拟数据库查询返回用户
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.first.return_value = mock_user
        
        service.db.query.return_value = mock_query
        
        # 执行测试
        with pytest.raises(PermissionError, match="Only teachers can share images to class"):
            service.share_image_to_class(
                image_id=mock_image.id,
                user_id=mock_user.id,
                class_id=mock_class.id
            )
    
    def test_share_image_to_class_user_not_found(self, service, mock_class, mock_image):
        """测试用户不存在时分享图像失败"""
        user_id = uuid4()
        
        # 模拟数据库查询返回None
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.first.return_value = None
        
        service.db.query.return_value = mock_query
        
        # 执行测试
        with pytest.raises(PermissionError, match="Only teachers can share images to class"):
            service.share_image_to_class(
                image_id=mock_image.id,
                user_id=user_id,
                class_id=mock_class.id
            )
    
    def test_share_image_to_class_class_not_found(self, service, mock_user, mock_image):
        """测试班级不存在时分享图像失败"""
        class_id = uuid4()
        mock_user.role = UserRole.TEACHER
        
        # 模拟数据库查询
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.first.side_effect = [
            mock_user,  # 用户存在
            None        # 班级不存在
        ]
        
        service.db.query.return_value = mock_query
        
        # 执行测试
        with pytest.raises(PermissionError, match="Class not found or you are not the teacher of this class"):
            service.share_image_to_class(
                image_id=mock_image.id,
                user_id=mock_user.id,
                class_id=class_id
            )
    
    def test_share_image_to_class_not_class_teacher(self, service, mock_user, mock_class, mock_image):
        """测试教师不是该班级的教师时分享图像失败"""
        other_teacher_id = uuid4()
        mock_user.role = UserRole.TEACHER
        mock_class.teacher_id = other_teacher_id  # 不同的教师ID
        
        # 模拟数据库查询
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.first.side_effect = [
            mock_user,    # 用户存在
            None          # 班级查询失败（因为teacher_id不匹配）
        ]
        
        service.db.query.return_value = mock_query
        
        # 执行测试
        with pytest.raises(PermissionError, match="Class not found or you are not the teacher of this class"):
            service.share_image_to_class(
                image_id=mock_image.id,
                user_id=mock_user.id,
                class_id=mock_class.id
            )
    
    def test_share_image_to_class_image_not_found(self, service, mock_user, mock_class):
        """测试图像不存在时分享失败"""
        image_id = uuid4()
        mock_user.role = UserRole.TEACHER
        
        # 模拟数据库查询
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.first.side_effect = [
            mock_user,    # 用户存在
            mock_class,   # 班级存在
            None          # 图像不存在
        ]
        
        service.db.query.return_value = mock_query
        
        # 执行测试
        with pytest.raises(ValueError, match="Image .* not found or access denied"):
            service.share_image_to_class(
                image_id=image_id,
                user_id=mock_user.id,
                class_id=mock_class.id
            )
    
    def test_share_image_to_class_image_not_owned(self, service, mock_user, mock_class, mock_image):
        """测试分享不属于自己的图像失败"""
        other_user_id = uuid4()
        mock_user.role = UserRole.TEACHER
        mock_image.user_id = other_user_id  # 图像属于其他用户
        
        # 模拟数据库查询
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.first.side_effect = [
            mock_user,    # 用户存在
            mock_class,   # 班级存在
            None          # 图像查询失败（因为user_id不匹配）
        ]
        
        service.db.query.return_value = mock_query
        
        # 执行测试
        with pytest.raises(ValueError, match="Image .* not found or access denied"):
            service.share_image_to_class(
                image_id=mock_image.id,
                user_id=mock_user.id,
                class_id=mock_class.id
            )
    
    def test_share_image_to_class_without_description(self, service, mock_user, mock_class, mock_image):
        """测试不提供描述时分享图像"""
        mock_user.role = UserRole.TEACHER
        original_description = mock_image.user_description
        
        # 模拟数据库查询
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.first.side_effect = [
            mock_user,    # 用户查询
            mock_class,   # 班级查询
            mock_image    # 图像查询
        ]
        
        service.db.query.return_value = mock_query
        service.db.commit = MagicMock()
        service.db.refresh = MagicMock()
        
        # 执行测试（不提供description）
        result = service.share_image_to_class(
            image_id=mock_image.id,
            user_id=mock_user.id,
            class_id=mock_class.id
        )
        
        # 验证结果
        assert result == mock_image
        assert mock_image.is_shared_to_class == True
        assert mock_image.class_id == mock_class.id
        assert mock_image.user_description == original_description  # 描述不变
        assert service.db.commit.called
        assert service.db.refresh.called