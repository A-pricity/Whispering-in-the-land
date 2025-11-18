"""
AI适配器架构单元测试
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from uuid import uuid4

from ai_adapters import (
    AIServiceAdapter,
    ModelScopeAdapter,
    ZhipuAdapter,
    OpenAIAdapter,
    AIServiceFactory,
    AIServiceException
)
from ai_scheduler import AITaskScheduler, call_ai_service_with_retry


@pytest.mark.unit
@pytest.mark.ai
class TestAIServiceFactory:
    """AI服务工厂测试"""
    
    def test_create_modelscope_adapter(self):
        """测试创建魔搭适配器"""
        adapter = AIServiceFactory.create_adapter("modelscope", "test_key")
        assert isinstance(adapter, ModelScopeAdapter)
        assert adapter.api_key == "test_key"
    
    def test_create_zhipu_adapter(self):
        """测试创建智谱适配器"""
        adapter = AIServiceFactory.create_adapter("zhipu", "test_key")
        assert isinstance(adapter, ZhipuAdapter)
        assert adapter.api_key == "test_key"
    
    def test_create_openai_adapter(self):
        """测试创建OpenAI适配器"""
        adapter = AIServiceFactory.create_adapter("openai", "test_key")
        assert isinstance(adapter, OpenAIAdapter)
        assert adapter.api_key == "test_key"
    
    def test_create_adapter_case_insensitive(self):
        """测试服务商名称大小写不敏感"""
        adapter1 = AIServiceFactory.create_adapter("ModelScope", "test_key")
        adapter2 = AIServiceFactory.create_adapter("MODELSCOPE", "test_key")
        assert isinstance(adapter1, ModelScopeAdapter)
        assert isinstance(adapter2, ModelScopeAdapter)
    
    def test_create_adapter_unsupported_provider(self):
        """测试不支持的服务商"""
        with pytest.raises(ValueError, match="Unsupported provider"):
            AIServiceFactory.create_adapter("unknown_provider", "test_key")
    
    def test_register_new_adapter(self):
        """测试注册新适配器"""
        class CustomAdapter(AIServiceAdapter):
            def generate_text(self, prompt: str, **kwargs) -> str:
                return "custom text"
            
            def generate_image(self, prompt: str, **kwargs) -> str:
                return "custom_image_url"
            
            def validate_api_key(self) -> bool:
                return True
        
        AIServiceFactory.register_adapter("custom", CustomAdapter)
        adapter = AIServiceFactory.create_adapter("custom", "test_key")
        assert isinstance(adapter, CustomAdapter)
    
    def test_get_supported_providers(self):
        """测试获取支持的服务商列表"""
        providers = AIServiceFactory.get_supported_providers()
        assert "modelscope" in providers
        assert "zhipu" in providers
        assert "openai" in providers


@pytest.mark.unit
@pytest.mark.ai
class TestModelScopeAdapter:
    """魔搭适配器测试"""
    
    def test_initialization(self):
        """测试适配器初始化"""
        adapter = ModelScopeAdapter("test_api_key")
        assert adapter.api_key == "test_api_key"
        assert adapter.get_provider_name() == "modelscope"
    
    def test_generate_text_not_implemented(self):
        """测试文本生成（未实现SDK集成）"""
        adapter = ModelScopeAdapter("test_key")
        with pytest.raises(AIServiceException):
            adapter.generate_text("测试提示词")
    
    def test_generate_image_not_implemented(self):
        """测试图像生成（未实现SDK集成）"""
        adapter = ModelScopeAdapter("test_key")
        with pytest.raises(AIServiceException):
            adapter.generate_image("测试提示词")
    
    def test_validate_api_key(self):
        """测试API密钥验证"""
        adapter = ModelScopeAdapter("test_key")
        # 当前返回True，实际应该调用API验证
        assert adapter.validate_api_key() == True


@pytest.mark.unit
@pytest.mark.ai
class TestZhipuAdapter:
    """智谱适配器测试"""
    
    def test_initialization(self):
        """测试适配器初始化"""
        adapter = ZhipuAdapter("test_api_key")
        assert adapter.api_key == "test_api_key"
        assert adapter.get_provider_name() == "zhipu"
    
    def test_generate_text_not_implemented(self):
        """测试文本生成（未实现SDK集成）"""
        adapter = ZhipuAdapter("test_key")
        with pytest.raises(AIServiceException):
            adapter.generate_text("测试提示词")


@pytest.mark.unit
@pytest.mark.ai
class TestOpenAIAdapter:
    """OpenAI适配器测试"""
    
    def test_initialization(self):
        """测试适配器初始化"""
        adapter = OpenAIAdapter("test_api_key")
        assert adapter.api_key == "test_api_key"
        assert adapter.get_provider_name() == "openai"
    
    def test_generate_text_not_implemented(self):
        """测试文本生成（未实现SDK集成）"""
        adapter = OpenAIAdapter("test_key")
        with pytest.raises(AIServiceException):
            adapter.generate_text("测试提示词")


@pytest.mark.unit
@pytest.mark.ai
class TestAITaskScheduler:
    """AI任务调度器测试"""
    
    @pytest.fixture
    def mock_db_session(self):
        """模拟数据库会话"""
        return MagicMock()
    
    @pytest.fixture
    def scheduler(self, mock_db_session):
        """创建调度器实例"""
        return AITaskScheduler(mock_db_session)
    
    def test_initialization(self, mock_db_session):
        """测试调度器初始化"""
        scheduler = AITaskScheduler(mock_db_session)
        assert scheduler.db == mock_db_session
    
    def test_get_active_adapter_no_key(self, scheduler, mock_db_session):
        """测试获取适配器时没有激活的密钥"""
        mock_db_session.query.return_value.filter.return_value.first.return_value = None
        
        with pytest.raises(ValueError, match="未配置.*功能的API密钥"):
            scheduler.get_active_adapter(uuid4(), "text_generation")
    
    @patch('ai_scheduler.encryption_service')
    @patch('ai_scheduler.AIServiceFactory')
    def test_get_active_adapter_success(
        self,
        mock_factory,
        mock_encryption,
        scheduler,
        mock_db_session
    ):
        """测试成功获取适配器"""
        # 模拟数据库返回API密钥记录
        mock_key = MagicMock()
        mock_key.provider.value = "modelscope"
        mock_key.encrypted_key = "encrypted_key"
        mock_db_session.query.return_value.filter.return_value.first.return_value = mock_key
        
        # 模拟解密
        mock_encryption.decrypt.return_value = "decrypted_key"
        
        # 模拟工厂创建适配器
        mock_adapter = MagicMock()
        mock_factory.create_adapter.return_value = mock_adapter
        
        # 执行
        result = scheduler.get_active_adapter(uuid4(), "text_generation")
        
        # 验证
        assert result == mock_adapter
        mock_encryption.decrypt.assert_called_once_with("encrypted_key")
        mock_factory.create_adapter.assert_called_once_with("modelscope", "decrypted_key")
    
    def test_get_user_active_keys(self, scheduler, mock_db_session):
        """测试获取用户激活的密钥"""
        # 模拟数据库返回
        mock_key1 = MagicMock()
        mock_key1.function_type.value = "text_generation"
        mock_key1.provider.value = "modelscope"
        mock_key1.name = "魔搭文本"
        
        mock_key2 = MagicMock()
        mock_key2.function_type.value = "image_generation"
        mock_key2.provider.value = "zhipu"
        mock_key2.name = "智谱图像"
        
        mock_db_session.query.return_value.filter.return_value.all.return_value = [
            mock_key1, mock_key2
        ]
        
        # 执行
        result = scheduler.get_user_active_keys(uuid4())
        
        # 验证
        assert "text_generation" in result
        assert "image_generation" in result
        assert result["text_generation"]["provider"] == "modelscope"
        assert result["image_generation"]["provider"] == "zhipu"
    
    def test_validate_user_configuration_valid(self, scheduler, mock_db_session):
        """测试验证用户配置（配置完整）"""
        # 模拟已配置的密钥
        mock_key = MagicMock()
        mock_key.function_type.value = "text_generation"
        mock_key.provider.value = "modelscope"
        mock_key.name = "测试密钥"
        
        mock_db_session.query.return_value.filter.return_value.all.return_value = [mock_key]
        
        # 执行
        result = scheduler.validate_user_configuration(uuid4(), ["text_generation"])
        
        # 验证
        assert result["is_valid"] == True
        assert len(result["missing_functions"]) == 0
    
    def test_validate_user_configuration_missing(self, scheduler, mock_db_session):
        """测试验证用户配置（缺少配置）"""
        mock_db_session.query.return_value.filter.return_value.all.return_value = []
        
        # 执行
        result = scheduler.validate_user_configuration(
            uuid4(),
            ["text_generation", "image_generation"]
        )
        
        # 验证
        assert result["is_valid"] == False
        assert "text_generation" in result["missing_functions"]
        assert "image_generation" in result["missing_functions"]


@pytest.mark.unit
@pytest.mark.ai
class TestRetryMechanism:
    """重试机制测试"""
    
    def test_call_ai_service_success_first_try(self):
        """测试第一次调用就成功"""
        mock_adapter = MagicMock()
        mock_adapter.generate_text.return_value = "成功结果"
        
        result = call_ai_service_with_retry(
            mock_adapter,
            "generate_text",
            "测试提示词"
        )
        
        assert result == "成功结果"
        assert mock_adapter.generate_text.call_count == 1
    
    def test_call_ai_service_success_after_retry(self):
        """测试重试后成功"""
        mock_adapter = MagicMock()
        # 前两次失败，第三次成功
        mock_adapter.generate_text.side_effect = [
            Exception("第一次失败"),
            Exception("第二次失败"),
            "成功结果"
        ]
        
        result = call_ai_service_with_retry(
            mock_adapter,
            "generate_text",
            "测试提示词",
            max_retries=3
        )
        
        assert result == "成功结果"
        assert mock_adapter.generate_text.call_count == 3
    
    def test_call_ai_service_max_retries_exceeded(self):
        """测试超过最大重试次数"""
        mock_adapter = MagicMock()
        mock_adapter.generate_text.side_effect = Exception("持续失败")
        mock_adapter.get_provider_name.return_value = "test_provider"
        
        with pytest.raises(AIServiceException, match="已重试.*次"):
            call_ai_service_with_retry(
                mock_adapter,
                "generate_text",
                "测试提示词",
                max_retries=3
            )
        
        assert mock_adapter.generate_text.call_count == 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
