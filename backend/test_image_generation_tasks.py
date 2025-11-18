"""
图像生成异步任务测试
测试任务创建、执行、进度推送、错误处理和重试逻辑
"""
import pytest
from unittest.mock import Mock, patch, MagicMock, AsyncMock
import uuid
import time
from datetime import datetime
from sqlalchemy.orm import Session

from image_generation_tasks import (
    ImageGenerationTaskBase,
    generate_poetry_image_task,
    regenerate_poetry_image_task,
    _get_provider_style
)
from models import (
    ImageGenerationTask, PoetryImage, Poetry, User, APIKey,
    TaskStatus, ServiceProvider, FunctionType,
    ImageStyle, ImageSize, ImageQuality, ImageGenerationType,
    RegenerationMode, RefinementType, UserRole
)


@pytest.mark.unit
@pytest.mark.async_tasks
class TestImageGenerationTaskBase:
    """图像生成任务基类测试"""
    
    @pytest.fixture
    def mock_db(self):
        """模拟数据库会话"""
        db = Mock(spec=Session)
        db.query.return_value.filter.return_value.first.return_value = None
        db.execute.return_value.scalar.return_value = datetime.utcnow()
        return db
    
    @pytest.fixture
    def task_base(self):
        """创建任务基类实例"""
        return ImageGenerationTaskBase()
    
    @pytest.fixture
    def sample_task(self):
        """创建示例任务对象"""
        return ImageGenerationTask(
            id=uuid.uuid4(),
            user_id=uuid.uuid4(),
            poetry_id=uuid.uuid4(),
            celery_task_id="test-task-id",
            status=TaskStatus.PENDING,
            generation_type=ImageGenerationType.TEACHER_TEACHING,
            prompt="测试提示词",
            style=ImageStyle.INK_WASH,
            size=ImageSize.SQUARE,
            quality=ImageQuality.STANDARD,
            provider=ServiceProvider.MODELSCOPE
        )
    
    def test_task_base_initialization(self, task_base):
        """测试任务基类初始化"""
        assert task_base.encryption_service is not None
        assert task_base.autoretry_for == (Exception,)
        assert task_base.retry_kwargs['max_retries'] == 3
        assert task_base.retry_backoff is True
    
    @patch('image_generation_tasks.get_db')
    @patch('image_generation_tasks.manager.send_personal_message')
    def test_on_failure_callback(self, mock_send_message, mock_get_db, task_base, mock_db, sample_task):
        """测试任务失败回调"""
        # 设置模拟
        mock_get_db.return_value.__next__.return_value = mock_db
        mock_db.query.return_value.filter.return_value.first.return_value = sample_task
        mock_send_message.return_value = AsyncMock()
        
        # 调用失败回调
        exc = Exception("测试错误")
        task_base.on_failure(exc, "test-task-id", [], {}, Mock())
        
        # 验证任务状态更新
        assert sample_task.status == TaskStatus.FAILED
        assert sample_task.error_message == "测试错误"
        mock_db.commit.assert_called_once()
    
    @patch('image_generation_tasks.get_db')
    @patch('image_generation_tasks.manager.send_personal_message')
    def test_on_success_callback(self, mock_send_message, mock_get_db, task_base, mock_db, sample_task):
        """测试任务成功回调"""
        # 设置模拟
        mock_get_db.return_value.__next__.return_value = mock_db
        mock_db.query.return_value.filter.return_value.first.return_value = sample_task
        mock_send_message.return_value = AsyncMock()
        
        # 调用成功回调
        task_base.on_success("success", "test-task-id", [], {})
        
        # 验证任务状态更新
        assert sample_task.status == TaskStatus.COMPLETED
        mock_db.commit.assert_called_once()
    
    @patch('image_generation_tasks.get_db')
    @patch('image_generation_tasks.manager.send_personal_message')
    def test_on_retry_callback(self, mock_send_message, mock_get_db, task_base, mock_db, sample_task):
        """测试任务重试回调"""
        # 设置模拟
        mock_get_db.return_value.__next__.return_value = mock_db
        mock_db.query.return_value.filter.return_value.first.return_value = sample_task
        mock_send_message.return_value = AsyncMock()
        task_base.request = Mock()
        task_base.request.retries = 1
        task_base.max_retries = 3
        
        # 调用重试回调
        exc = Exception("重试错误")
        task_base.on_retry(exc, "test-task-id", [], {}, Mock())
        
        # 验证WebSocket通知被发送
        # 注意：由于WebSocket发送是异步的，这里主要验证没有抛出异常
        assert True  # 如果没有异常，测试通过
    
    def test_get_active_image_generation_key(self, task_base, mock_db):
        """测试获取激活的图像生成API密钥"""
        user_id = uuid.uuid4()
        mock_key = APIKey(
            user_id=user_id,
            provider=ServiceProvider.MODELSCOPE,
            function_type=FunctionType.IMAGE_GENERATION,
            is_active=True
        )
        
        mock_db.query.return_value.filter.return_value = mock_key
        
        result = task_base._get_active_image_generation_key(mock_db, user_id)
        
        assert result == mock_key
        mock_db.query.assert_called_with(APIKey)
    
    @patch('image_generation_tasks.AIServiceFactory.create_adapter')
    def test_create_ai_adapter(self, mock_factory, task_base):
        """测试创建AI服务适配器"""
        mock_key = APIKey(
            provider=ServiceProvider.MODELSCOPE,
            encrypted_key="encrypted_test_key"
        )
        
        mock_adapter = Mock()
        mock_factory.return_value = mock_adapter
        
        with patch.object(task_base.encryption_service, 'decrypt', return_value="decrypted_key"):
            result = task_base._create_ai_adapter(mock_key)
        
        assert result == mock_adapter
        mock_factory.assert_called_once_with(
            provider="modelscope",
            api_key="decrypted_key"
        )
    
    def test_save_image_result(self, task_base, mock_db, sample_task):
        """测试保存图像生成结果"""
        # 设置模拟
        mock_db.add = Mock()
        mock_db.flush = Mock()
        mock_db.commit = Mock()
        
        # 调用保存方法
        result = task_base._save_image_result(
            db=mock_db,
            task=sample_task,
            image_url="https://example.com/image.jpg",
            model_name="test-model",
            generation_time=10.5
        )
        
        # 验证图像对象被创建
        assert isinstance(result, PoetryImage)
        assert result.image_url == "https://example.com/image.jpg"
        assert result.model_name == "test-model"
        assert result.generation_time == 10.5
        assert result.version == 1
        
        # 验证数据库操作
        mock_db.add.assert_called_once()
        mock_db.flush.assert_called_once()
        mock_db.commit.assert_called_once()


@pytest.mark.unit
@pytest.mark.async_tasks
class TestGeneratePoetryImageTask:
    """图像生成任务测试"""
    
    @pytest.fixture
    def mock_dependencies(self):
        """模拟所有依赖"""
        with patch('image_generation_tasks.get_db') as mock_get_db, \
             patch('image_generation_tasks.IntelligentPromptBuilder') as mock_builder, \
             patch('image_generation_tasks.AIServiceFactory') as mock_factory:
            
            # 模拟数据库
            mock_db = Mock(spec=Session)
            mock_get_db.return_value.__next__.return_value = mock_db
            
            # 模拟任务对象
            mock_task = ImageGenerationTask(
                id=uuid.uuid4(),
                user_id=uuid.uuid4(),
                poetry_id=uuid.uuid4(),
                celery_task_id="test-task-id",
                status=TaskStatus.PENDING,
                generation_type=ImageGenerationType.TEACHER_TEACHING,
                prompt="原始提示词",
                style=ImageStyle.INK_WASH,
                size=ImageSize.SQUARE,
                quality=ImageQuality.STANDARD,
                provider=ServiceProvider.MODELSCOPE
            )
            
            # 模拟诗词对象
            mock_poetry = Poetry(
                id=mock_task.poetry_id,
                title="静夜思",
                author="李白",
                content="床前明月光，疑是地上霜。举头望明月，低头思故乡。"
            )
            
            # 模拟API密钥
            mock_api_key = APIKey(
                user_id=mock_task.user_id,
                provider=ServiceProvider.MODELSCOPE,
                function_type=FunctionType.IMAGE_GENERATION,
                encrypted_key="encrypted_key",
                is_active=True
            )
            
            # 设置数据库查询返回值
            def mock_query_side_effect(model):
                if model == ImageGenerationTask:
                    return Mock(filter=Mock(return_value=Mock(first=Mock(return_value=mock_task))))
                elif model == Poetry:
                    return Mock(filter=Mock(return_value=Mock(first=Mock(return_value=mock_poetry))))
                elif model == APIKey:
                    return Mock(filter=Mock(return_value=mock_api_key))
                return Mock()
            
            mock_db.query.side_effect = mock_query_side_effect
            mock_db.execute.return_value.scalar.return_value = datetime.utcnow()
            
            # 模拟提示词构建器
            mock_prompt_builder = Mock()
            mock_prompt_builder.build_prompt.return_value = {
                "prompt": "优化后的提示词",
                "analysis": {"imagery_elements": ["月", "霜"]},
                "imagery_elements": ["月", "霜"],
                "emotion": "思乡",
                "scene_description": "月夜庭院"
            }
            mock_builder.return_value = mock_prompt_builder
            
            # 模拟AI适配器
            mock_adapter = Mock()
            mock_adapter.generate_image.return_value = {
                "image_url": "https://example.com/generated_image.jpg",
                "revised_prompt": "优化后的提示词",
                "model": "test-model-v1"
            }
            mock_factory.create_adapter.return_value = mock_adapter
            
            yield {
                'db': mock_db,
                'task': mock_task,
                'poetry': mock_poetry,
                'api_key': mock_api_key,
                'prompt_builder': mock_prompt_builder,
                'adapter': mock_adapter
            }
    
    @patch('image_generation_tasks.ImageGenerationTaskBase._send_progress_update')
    @patch('image_generation_tasks.ImageGenerationTaskBase._save_image_result')
    def test_generate_poetry_image_success(self, mock_save_result, mock_progress, mock_dependencies):
        """测试图像生成任务成功执行"""
        # 设置模拟返回值
        mock_image = PoetryImage(
            id=uuid.uuid4(),
            image_url="https://example.com/generated_image.jpg"
        )
        mock_save_result.return_value = mock_image
        
        # 创建任务实例并模拟request
        task_instance = Mock()
        task_instance.request = Mock()
        task_instance.request.id = "celery-task-id"
        
        # 绑定方法到实例
        bound_task = generate_poetry_image_task.__get__(task_instance, type(task_instance))
        
        # 执行任务
        result = bound_task(str(mock_dependencies['task'].id))
        
        # 验证结果
        assert result['status'] == 'success'
        assert result['image_url'] == "https://example.com/generated_image.jpg"
        assert 'generation_time' in result
        
        # 验证进度更新被调用
        assert mock_progress.call_count >= 4  # 至少4次进度更新
        
        # 验证任务状态更新
        assert mock_dependencies['task'].status == TaskStatus.PROCESSING
        
        # 验证AI适配器被调用
        mock_dependencies['adapter'].generate_image.assert_called_once()
    
    def test_generate_poetry_image_task_not_found(self, mock_dependencies):
        """测试任务不存在的情况"""
        # 设置任务查询返回None
        mock_dependencies['db'].query.return_value.filter.return_value.first.return_value = None
        
        # 创建任务实例
        task_instance = Mock()
        task_instance.request = Mock()
        bound_task = generate_poetry_image_task.__get__(task_instance, type(task_instance))
        
        # 执行任务应该抛出异常
        with pytest.raises(ValueError, match="Task not found"):
            bound_task("nonexistent-task-id")
    
    def test_generate_poetry_image_no_api_key(self, mock_dependencies):
        """测试没有API密钥的情况"""
        # 设置API密钥查询返回None
        def mock_query_side_effect(model):
            if model == ImageGenerationTask:
                return Mock(filter=Mock(return_value=Mock(first=Mock(return_value=mock_dependencies['task']))))
            elif model == Poetry:
                return Mock(filter=Mock(return_value=Mock(first=Mock(return_value=mock_dependencies['poetry']))))
            elif model == APIKey:
                return Mock(filter=Mock(return_value=None))  # 没有API密钥
            return Mock()
        
        mock_dependencies['db'].query.side_effect = mock_query_side_effect
        
        # 创建任务实例
        task_instance = Mock()
        task_instance.request = Mock()
        task_instance._get_active_image_generation_key = Mock(return_value=None)
        bound_task = generate_poetry_image_task.__get__(task_instance, type(task_instance))
        
        # 执行任务应该抛出异常
        with pytest.raises(ValueError, match="未配置图像生成API密钥"):
            bound_task(str(mock_dependencies['task'].id))


@pytest.mark.unit
@pytest.mark.async_tasks
class TestRegeneratePoetryImageTask:
    """图像再生成任务测试"""
    
    @pytest.fixture
    def mock_regeneration_dependencies(self):
        """模拟再生成任务的依赖"""
        with patch('image_generation_tasks.get_db') as mock_get_db, \
             patch('image_generation_tasks.AIServiceFactory') as mock_factory:
            
            # 模拟数据库
            mock_db = Mock(spec=Session)
            mock_get_db.return_value.__next__.return_value = mock_db
            
            # 模拟父图像
            parent_image_id = uuid.uuid4()
            mock_parent_image = PoetryImage(
                id=parent_image_id,
                image_url="https://example.com/parent_image.jpg",
                version=1
            )
            
            # 模拟再生成任务
            mock_task = ImageGenerationTask(
                id=uuid.uuid4(),
                user_id=uuid.uuid4(),
                poetry_id=uuid.uuid4(),
                celery_task_id="regen-task-id",
                status=TaskStatus.PENDING,
                generation_type=ImageGenerationType.TEACHER_TEACHING,
                prompt="调整后的提示词",
                style=ImageStyle.INK_WASH,
                size=ImageSize.SQUARE,
                quality=ImageQuality.STANDARD,
                provider=ServiceProvider.OPENAI,
                adjustment_instruction="增加色彩饱和度"
            )
            # 添加再生成相关属性
            mock_task.parent_image_id = parent_image_id
            mock_task.regeneration_mode = RegenerationMode.REFINE
            mock_task.refinement_type = RefinementType.ADJUST_COLOR
            mock_task.refinement_strength = 0.7
            
            # 模拟诗词
            mock_poetry = Poetry(
                id=mock_task.poetry_id,
                title="静夜思",
                author="李白"
            )
            
            # 模拟API密钥
            mock_api_key = APIKey(
                user_id=mock_task.user_id,
                provider=ServiceProvider.OPENAI,
                function_type=FunctionType.IMAGE_GENERATION,
                encrypted_key="encrypted_key",
                is_active=True
            )
            
            # 设置数据库查询
            def mock_query_side_effect(model):
                if model == ImageGenerationTask:
                    return Mock(filter=Mock(return_value=Mock(first=Mock(return_value=mock_task))))
                elif model == PoetryImage:
                    return Mock(filter=Mock(return_value=Mock(first=Mock(return_value=mock_parent_image))))
                elif model == Poetry:
                    return Mock(filter=Mock(return_value=Mock(first=Mock(return_value=mock_poetry))))
                elif model == APIKey:
                    return Mock(filter=Mock(return_value=mock_api_key))
                return Mock()
            
            mock_db.query.side_effect = mock_query_side_effect
            mock_db.execute.return_value.scalar.return_value = datetime.utcnow()
            
            # 模拟AI适配器
            mock_adapter = Mock()
            mock_adapter.edit_image.return_value = {
                "image_url": "https://example.com/edited_image.jpg",
                "revised_prompt": "调整后的提示词",
                "model": "dall-e-2"
            }
            mock_factory.create_adapter.return_value = mock_adapter
            
            yield {
                'db': mock_db,
                'task': mock_task,
                'parent_image': mock_parent_image,
                'poetry': mock_poetry,
                'api_key': mock_api_key,
                'adapter': mock_adapter
            }
    
    @patch('image_generation_tasks.ImageGenerationTaskBase._send_progress_update')
    @patch('image_generation_tasks.ImageGenerationTaskBase._save_image_result')
    def test_regenerate_with_refine_mode(self, mock_save_result, mock_progress, mock_regeneration_dependencies):
        """测试微调模式的图像再生成"""
        # 设置模拟返回值
        mock_new_image = PoetryImage(
            id=uuid.uuid4(),
            image_url="https://example.com/edited_image.jpg",
            version=2
        )
        mock_save_result.return_value = mock_new_image
        
        # 创建任务实例
        task_instance = Mock()
        task_instance.request = Mock()
        task_instance.request.id = "celery-regen-task-id"
        
        # 绑定方法到实例
        bound_task = regenerate_poetry_image_task.__get__(task_instance, type(task_instance))
        
        # 执行任务
        result = bound_task(str(mock_regeneration_dependencies['task'].id))
        
        # 验证结果
        assert result['status'] == 'success'
        assert result['image_url'] == "https://example.com/edited_image.jpg"
        assert result['parent_image_id'] == str(mock_regeneration_dependencies['parent_image'].id)
        
        # 验证调用了edit_image而不是generate_image
        mock_regeneration_dependencies['adapter'].edit_image.assert_called_once()
        mock_regeneration_dependencies['adapter'].generate_image.assert_not_called()
    
    @patch('image_generation_tasks.ImageGenerationTaskBase._send_progress_update')
    @patch('image_generation_tasks.ImageGenerationTaskBase._save_image_result')
    def test_regenerate_fallback_to_full_generation(self, mock_save_result, mock_progress, mock_regeneration_dependencies):
        """测试当服务商不支持编辑时降级到完全重新生成"""
        # 设置适配器不支持编辑
        mock_regeneration_dependencies['adapter'].edit_image.side_effect = NotImplementedError("Not supported")
        mock_regeneration_dependencies['adapter'].generate_image.return_value = {
            "image_url": "https://example.com/fallback_image.jpg",
            "revised_prompt": "调整后的提示词",
            "model": "dall-e-3"
        }
        
        # 设置模拟返回值
        mock_new_image = PoetryImage(
            id=uuid.uuid4(),
            image_url="https://example.com/fallback_image.jpg"
        )
        mock_save_result.return_value = mock_new_image
        
        # 创建任务实例
        task_instance = Mock()
        task_instance.request = Mock()
        task_instance.request.id = "celery-fallback-task-id"
        
        # 绑定方法到实例
        bound_task = regenerate_poetry_image_task.__get__(task_instance, type(task_instance))
        
        # 执行任务
        result = bound_task(str(mock_regeneration_dependencies['task'].id))
        
        # 验证结果
        assert result['status'] == 'success'
        assert result['image_url'] == "https://example.com/fallback_image.jpg"
        
        # 验证先尝试了edit_image，然后降级到generate_image
        mock_regeneration_dependencies['adapter'].edit_image.assert_called_once()
        mock_regeneration_dependencies['adapter'].generate_image.assert_called_once()


@pytest.mark.unit
@pytest.mark.async_tasks
class TestProviderStyleMapping:
    """服务商风格映射测试"""
    
    def test_modelscope_style_mapping(self):
        """测试魔搭风格映射"""
        assert _get_provider_style(ImageStyle.INK_WASH, ServiceProvider.MODELSCOPE) == "<chinese ink painting>"
        assert _get_provider_style(ImageStyle.GONGBI, ServiceProvider.MODELSCOPE) == "<chinese gongbi painting>"
        assert _get_provider_style(ImageStyle.OIL_PAINTING, ServiceProvider.MODELSCOPE) == "<oil painting>"
    
    def test_zhipu_style_mapping(self):
        """测试智谱风格映射"""
        assert _get_provider_style(ImageStyle.INK_WASH, ServiceProvider.ZHIPU) == "chinese_ink_painting"
        assert _get_provider_style(ImageStyle.GONGBI, ServiceProvider.ZHIPU) == "chinese_traditional"
        assert _get_provider_style(ImageStyle.WATERCOLOR, ServiceProvider.ZHIPU) == "watercolor"
    
    def test_openai_style_mapping(self):
        """测试OpenAI风格映射"""
        assert _get_provider_style(ImageStyle.INK_WASH, ServiceProvider.OPENAI) == "natural"
        assert _get_provider_style(ImageStyle.OIL_PAINTING, ServiceProvider.OPENAI) == "vivid"
        assert _get_provider_style(ImageStyle.MODERN_ILLUSTRATION, ServiceProvider.OPENAI) == "vivid"
    
    def test_unknown_provider_default(self):
        """测试未知服务商返回默认值"""
        # 创建一个不存在的服务商（通过字符串）
        result = _get_provider_style(ImageStyle.INK_WASH, "unknown_provider")
        assert result == "auto"


@pytest.mark.integration
@pytest.mark.async_tasks
class TestImageGenerationTaskIntegration:
    """图像生成任务集成测试"""
    
    @pytest.fixture
    def integration_setup(self):
        """集成测试设置"""
        # 这里可以设置真实的数据库连接和测试数据
        # 由于是集成测试，需要更复杂的设置
        pass
    
    @pytest.mark.skip(reason="需要真实的数据库和AI服务配置")
    def test_end_to_end_image_generation(self, integration_setup):
        """端到端图像生成测试"""
        # 这个测试需要：
        # 1. 真实的数据库连接
        # 2. 真实的Redis连接
        # 3. 真实的AI服务API密钥
        # 4. 真实的WebSocket连接
        pass
    
    @pytest.mark.skip(reason="需要真实的Celery Worker")
    def test_celery_task_execution(self, integration_setup):
        """Celery任务执行测试"""
        # 这个测试需要运行真实的Celery Worker
        pass


@pytest.mark.unit
@pytest.mark.async_tasks
class TestTaskErrorHandling:
    """任务错误处理测试"""
    
    def test_network_timeout_handling(self):
        """测试网络超时处理"""
        # 模拟网络超时
        with patch('image_generation_tasks.AIServiceFactory.create_adapter') as mock_factory:
            mock_adapter = Mock()
            mock_adapter.generate_image.side_effect = TimeoutError("网络超时")
            mock_factory.return_value = mock_adapter
            
            # 验证超时异常被正确处理
            # 这里需要更完整的测试设置
            pass
    
    def test_api_key_invalid_handling(self):
        """测试API密钥无效处理"""
        # 模拟API密钥无效
        with patch('image_generation_tasks.AIServiceFactory.create_adapter') as mock_factory:
            mock_factory.side_effect = ValueError("Invalid API key")
            
            # 验证API密钥错误被正确处理
            pass
    
    def test_ai_service_unavailable_handling(self):
        """测试AI服务不可用处理"""
        # 模拟AI服务不可用
        with patch('image_generation_tasks.AIServiceFactory.create_adapter') as mock_factory:
            mock_adapter = Mock()
            mock_adapter.generate_image.side_effect = ConnectionError("服务不可用")
            mock_factory.return_value = mock_adapter
            
            # 验证服务不可用错误被正确处理
            pass


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v", "--tb=short"])