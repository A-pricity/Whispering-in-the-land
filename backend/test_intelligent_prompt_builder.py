"""
智能提示词构建服务单元测试
测试基础提示词构建、知识融合提示词、AI分析降级逻辑和缓存机制
"""
import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from uuid import uuid4

from intelligent_prompt_builder import IntelligentPromptBuilder
from rule_based_analyzer import RuleBasedAnalyzer
from models import (
    Poetry, APIKey, ServiceProvider, FunctionType,
    ImageStyle, ImageGenerationType
)
from ai_adapters import AIServiceException


@pytest.mark.unit
@pytest.mark.ai
class TestIntelligentPromptBuilder:
    """智能提示词构建器测试"""
    
    @pytest.fixture
    def mock_db_session(self):
        """模拟数据库会话"""
        return MagicMock()
    
    @pytest.fixture
    def mock_poetry(self):
        """模拟诗词对象"""
        poetry = Mock(spec=Poetry)
        poetry.id = uuid4()
        poetry.title = "静夜思"
        poetry.author = "李白"
        poetry.dynasty = "唐"
        poetry.content = "床前明月光，疑是地上霜。举头望明月，低头思故乡。"
        poetry.annotation = "表达诗人对故乡的思念之情"
        return poetry
    
    @pytest.fixture
    def prompt_builder(self, mock_db_session):
        """创建提示词构建器实例"""
        return IntelligentPromptBuilder(mock_db_session)
    
    @pytest.fixture
    def mock_api_key(self):
        """模拟API密钥"""
        api_key = Mock(spec=APIKey)
        api_key.provider = ServiceProvider.ZHIPU
        api_key.encrypted_key = "encrypted_test_key"
        return api_key
    
    def test_initialization(self, mock_db_session):
        """测试构建器初始化"""
        builder = IntelligentPromptBuilder(mock_db_session)
        assert builder.db == mock_db_session
        assert builder.cache_ttl == 3600
    
    @patch('intelligent_prompt_builder.redis_client')
    def test_build_prompt_basic(self, mock_redis, prompt_builder, mock_poetry):
        """测试基础提示词构建（无AI分析，使用规则引擎）"""
        # 模拟缓存未命中
        mock_redis.get.return_value = None
        
        # 模拟没有API密钥（触发规则引擎后备方案）
        prompt_builder.db.query.return_value.filter.return_value.first.return_value = None
        
        # 执行
        result = prompt_builder.build_prompt(
            poetry=mock_poetry,
            generation_type=ImageGenerationType.TEACHER_TEACHING,
            style=ImageStyle.INK_WASH
        )
        
        # 验证
        assert "prompt" in result
        assert "analysis" in result
        assert "imagery_elements" in result
        assert "emotion" in result
        assert "scene_description" in result
        
        # 验证提示词包含关键信息
        prompt = result["prompt"]
        assert "水墨画" in prompt
        assert "中国古典诗词意境图" in prompt
        
        # 验证分析结果包含月亮意象
        assert "月" in result["imagery_elements"]
    
    @patch('intelligent_prompt_builder.redis_client')
    def test_build_prompt_with_user_description(self, mock_redis, prompt_builder, mock_poetry):
        """测试带用户描述的提示词构建"""
        # 模拟缓存未命中
        mock_redis.get.return_value = None
        
        # 模拟没有API密钥
        prompt_builder.db.query.return_value.filter.return_value.first.return_value = None
        
        user_description = "强调月光的清冷感，增加雪花元素"
        
        # 执行
        result = prompt_builder.build_prompt(
            poetry=mock_poetry,
            generation_type=ImageGenerationType.STUDENT_CREATIVE,
            user_description=user_description,
            style=ImageStyle.INK_WASH
        )
        
        # 验证用户描述被包含在提示词中
        assert user_description in result["prompt"]
    
    @patch('intelligent_prompt_builder.redis_client')
    def test_build_prompt_knowledge_fusion(self, mock_redis, prompt_builder, mock_poetry):
        """测试知识融合提示词构建"""
        # 模拟缓存未命中
        mock_redis.get.return_value = None
        
        # 模拟没有API密钥
        prompt_builder.db.query.return_value.filter.return_value.first.return_value = None
        
        knowledge_points = ["意象:月", "情感:思乡", "背景:唐代"]
        
        # 执行
        result = prompt_builder.build_prompt(
            poetry=mock_poetry,
            generation_type=ImageGenerationType.KNOWLEDGE_FUSION,
            knowledge_points=knowledge_points,
            style=ImageStyle.GONGBI
        )
        
        # 验证知识点被融入提示词
        prompt = result["prompt"]
        assert "重点突出" in prompt
        assert "工笔画" in prompt
    
    @patch('intelligent_prompt_builder.redis_client')
    @patch.object(IntelligentPromptBuilder, '_get_text_adapter')
    def test_build_prompt_with_ai_analysis(
        self, 
        mock_get_adapter, 
        mock_redis, 
        prompt_builder, 
        mock_poetry, 
        mock_api_key
    ):
        """测试使用AI分析的提示词构建"""
        # 模拟缓存未命中
        mock_redis.get.return_value = None
        
        # 模拟有API密钥
        prompt_builder.db.query.return_value.filter.return_value.first.return_value = mock_api_key
        
        # 模拟AI适配器
        mock_adapter = MagicMock()
        mock_ai_response = json.dumps({
            "imagery_elements": ["月", "床", "霜"],
            "visual_elements": {
                "月": "皎洁的圆月悬挂在深蓝的夜空中，银光如水",
                "床": "古朴的木床静置在庭院中",
                "霜": "晶莹的白霜覆盖在地面上"
            },
            "emotion": "思乡",
            "emotion_description": "深深的思乡之情，营造温暖而忧伤的氛围",
            "scene_description": "月夜庭院，霜花满地，一人独坐思乡",
            "color_palette": ["银白", "深蓝", "暖黄"],
            "composition_suggestion": "月亮居上，人物居中，营造上下呼应",
            "time_and_weather": "深夜，晴朗，微寒",
            "dynasty_characteristics": "唐代风格，色彩浓郁，意境深远"
        }, ensure_ascii=False)
        
        mock_adapter.generate_text.return_value = mock_ai_response
        mock_get_adapter.return_value = mock_adapter
        
        user_id = str(uuid4())
        
        # 执行
        result = prompt_builder.build_prompt(
            poetry=mock_poetry,
            generation_type=ImageGenerationType.TEACHER_TEACHING,
            style=ImageStyle.INK_WASH,
            user_id=user_id
        )
        
        # 验证AI分析结果被使用
        assert result["imagery_elements"] == ["月", "床", "霜"]
        assert result["emotion"] == "思乡"
        assert "银白" in result["prompt"]
        assert "深蓝" in result["prompt"]
        
        # 验证缓存被调用
        mock_redis.setex.assert_called_once()
    
    @patch('intelligent_prompt_builder.redis_client')
    def test_ai_analysis_fallback_to_rules(self, mock_redis, prompt_builder, mock_poetry, mock_api_key):
        """测试AI分析失败时降级到规则引擎"""
        # 模拟缓存未命中
        mock_redis.get.return_value = None
        
        # 模拟有API密钥但AI调用失败
        prompt_builder.db.query.return_value.filter.return_value.first.return_value = mock_api_key
        
        with patch.object(prompt_builder, '_get_text_adapter') as mock_get_adapter:
            mock_adapter = MagicMock()
            mock_adapter.generate_text.side_effect = Exception("AI服务不可用")
            mock_get_adapter.return_value = mock_adapter
            
            user_id = str(uuid4())
            
            # 执行
            result = prompt_builder.build_prompt(
                poetry=mock_poetry,
                generation_type=ImageGenerationType.TEACHER_TEACHING,
                style=ImageStyle.INK_WASH,
                user_id=user_id
            )
            
            # 验证降级到规则引擎
            assert "prompt" in result
            assert "analysis" in result
            # 规则引擎应该识别出"月"意象
            assert "月" in result["imagery_elements"]
    
    @patch('intelligent_prompt_builder.redis_client')
    def test_cache_mechanism(self, mock_redis, prompt_builder, mock_poetry):
        """测试缓存机制"""
        # 模拟缓存命中
        cached_analysis = {
            "imagery_elements": ["月", "霜"],
            "visual_elements": {"月": "明亮的月亮", "霜": "白色的霜花"},
            "emotion": "思乡",
            "emotion_description": "思乡情感",
            "scene_description": "月夜思乡场景",
            "color_palette": ["银白", "深蓝"],
            "composition_suggestion": "月亮居上",
            "time_and_weather": "夜晚",
            "dynasty_characteristics": "唐代风格"
        }
        
        mock_redis.get.return_value = json.dumps(cached_analysis, ensure_ascii=False)
        
        # 执行
        result = prompt_builder.build_prompt(
            poetry=mock_poetry,
            generation_type=ImageGenerationType.TEACHER_TEACHING,
            style=ImageStyle.INK_WASH
        )
        
        # 验证使用了缓存的分析结果
        assert result["imagery_elements"] == ["月", "霜"]
        assert result["emotion"] == "思乡"
        
        # 验证没有调用数据库查询API密钥（因为使用了缓存）
        prompt_builder.db.query.assert_not_called()
    
    def test_get_analysis_cache_key(self, prompt_builder):
        """测试缓存键生成"""
        poetry_id = uuid4()
        
        # 测试无用户描述的缓存键
        key1 = prompt_builder._get_analysis_cache_key(poetry_id)
        assert key1 == f"poetry_analysis:{poetry_id}"
        
        # 测试有用户描述的缓存键
        user_description = "测试描述"
        key2 = prompt_builder._get_analysis_cache_key(poetry_id, user_description)
        assert key2.startswith(f"poetry_analysis:{poetry_id}:")
        assert len(key2.split(":")) == 3  # poetry_analysis:uuid:hash
    
    @patch('intelligent_prompt_builder.redis_client')
    def test_cache_get_and_set(self, mock_redis, prompt_builder):
        """测试缓存的获取和设置"""
        cache_key = "test_key"
        analysis_data = {"test": "data"}
        
        # 测试缓存获取
        mock_redis.get.return_value = json.dumps(analysis_data)
        result = prompt_builder._get_cached_analysis(cache_key)
        assert result == analysis_data
        
        # 测试缓存设置
        prompt_builder._cache_analysis(cache_key, analysis_data)
        mock_redis.setex.assert_called_with(
            cache_key,
            3600,
            json.dumps(analysis_data, ensure_ascii=False)
        )
    
    @patch('intelligent_prompt_builder.redis_client')
    def test_cache_error_handling(self, mock_redis, prompt_builder):
        """测试缓存错误处理"""
        cache_key = "test_key"
        
        # 测试缓存获取失败
        mock_redis.get.side_effect = Exception("Redis连接失败")
        result = prompt_builder._get_cached_analysis(cache_key)
        assert result is None
        
        # 测试缓存设置失败
        mock_redis.setex.side_effect = Exception("Redis写入失败")
        # 不应该抛出异常
        prompt_builder._cache_analysis(cache_key, {"test": "data"})
    
    def test_get_active_text_generation_key(self, prompt_builder, mock_api_key):
        """测试获取激活的文本生成API密钥"""
        user_id = str(uuid4())
        
        # 模拟数据库查询返回API密钥
        prompt_builder.db.query.return_value.filter.return_value.first.return_value = mock_api_key
        
        result = prompt_builder._get_active_text_generation_key(user_id)
        assert result == mock_api_key
        
        # 验证查询条件
        prompt_builder.db.query.assert_called_with(APIKey)
    
    def test_get_active_text_generation_key_not_found(self, prompt_builder):
        """测试获取API密钥时未找到"""
        user_id = str(uuid4())
        
        # 模拟数据库查询返回None
        prompt_builder.db.query.return_value.filter.return_value.first.return_value = None
        
        result = prompt_builder._get_active_text_generation_key(user_id)
        assert result is None
    
    @patch('intelligent_prompt_builder.ModelScopeAdapter')
    @patch('intelligent_prompt_builder.ZhipuAdapter')
    @patch('intelligent_prompt_builder.OpenAIAdapter')
    def test_get_text_adapter(
        self, 
        mock_openai_adapter, 
        mock_zhipu_adapter, 
        mock_modelscope_adapter,
        prompt_builder, 
        mock_api_key
    ):
        """测试获取文本适配器"""
        # 模拟解密服务
        with patch.object(prompt_builder.encryption_service, 'decrypt') as mock_decrypt:
            mock_decrypt.return_value = "decrypted_key"
            
            # 测试智谱适配器
            mock_api_key.provider = ServiceProvider.ZHIPU
            adapter = prompt_builder._get_text_adapter(mock_api_key)
            mock_zhipu_adapter.assert_called_once_with("decrypted_key")
            
            # 测试魔搭适配器
            mock_api_key.provider = ServiceProvider.MODELSCOPE
            adapter = prompt_builder._get_text_adapter(mock_api_key)
            mock_modelscope_adapter.assert_called_once_with("decrypted_key")
            
            # 测试OpenAI适配器
            mock_api_key.provider = ServiceProvider.OPENAI
            adapter = prompt_builder._get_text_adapter(mock_api_key)
            mock_openai_adapter.assert_called_once_with("decrypted_key")
    
    def test_get_text_adapter_unsupported_provider(self, prompt_builder, mock_api_key):
        """测试不支持的服务商"""
        # 创建一个不支持的服务商枚举值
        mock_api_key.provider = "unsupported_provider"
        
        with patch.object(prompt_builder.encryption_service, 'decrypt'):
            with pytest.raises(ValueError, match="Unsupported provider"):
                prompt_builder._get_text_adapter(mock_api_key)
    
    def test_parse_analysis_response_valid_json(self, prompt_builder):
        """测试解析有效的JSON响应"""
        response = '{"imagery_elements": ["月", "霜"], "emotion": "思乡"}'
        result = prompt_builder._parse_analysis_response(response)
        
        assert result["imagery_elements"] == ["月", "霜"]
        assert result["emotion"] == "思乡"
    
    def test_parse_analysis_response_json_in_text(self, prompt_builder):
        """测试从文本中提取JSON"""
        response = """
        这是AI的分析结果：
        
        ```json
        {"imagery_elements": ["月", "霜"], "emotion": "思乡"}
        ```
        
        希望这个分析对您有帮助。
        """
        
        result = prompt_builder._parse_analysis_response(response)
        assert result["imagery_elements"] == ["月", "霜"]
        assert result["emotion"] == "思乡"
    
    def test_parse_analysis_response_invalid(self, prompt_builder):
        """测试解析无效响应"""
        response = "这不是JSON格式的响应"
        
        with pytest.raises(ValueError, match="Failed to parse AI response as JSON"):
            prompt_builder._parse_analysis_response(response)
    
    def test_build_analysis_prompt(self, prompt_builder, mock_poetry):
        """测试构建意境分析提示词"""
        user_description = "强调月光的清冷感"
        
        prompt = prompt_builder._build_analysis_prompt(mock_poetry, user_description)
        
        # 验证提示词包含诗词信息
        assert mock_poetry.title in prompt
        assert mock_poetry.author in prompt
        assert mock_poetry.dynasty in prompt
        assert mock_poetry.content in prompt
        assert mock_poetry.annotation in prompt
        assert user_description in prompt
        
        # 验证提示词包含JSON格式要求
        assert "JSON格式" in prompt
        assert "imagery_elements" in prompt
    
    def test_generate_image_prompt_basic(self, prompt_builder, mock_poetry):
        """测试基础图像提示词生成"""
        analysis = {
            "imagery_elements": ["月", "霜"],
            "visual_elements": {
                "月": "皎洁的月亮悬挂在夜空中",
                "霜": "晶莹的白霜覆盖地面"
            },
            "emotion": "思乡",
            "emotion_description": "深深的思乡之情",
            "scene_description": "月夜庭院，霜花满地",
            "color_palette": ["银白", "深蓝"],
            "composition_suggestion": "月亮居上，营造上下呼应",
            "time_and_weather": "深夜，晴朗",
            "dynasty_characteristics": "唐代风格，意境深远"
        }
        
        prompt = prompt_builder._generate_image_prompt(
            poetry=mock_poetry,
            analysis=analysis,
            style=ImageStyle.INK_WASH,
            generation_type=ImageGenerationType.TEACHER_TEACHING
        )
        
        # 验证提示词包含关键信息
        assert "水墨画" in prompt
        assert "月夜庭院，霜花满地" in prompt
        assert "皎洁的月亮悬挂在夜空中" in prompt
        assert "深深的思乡之情" in prompt
        assert "银白、深蓝" in prompt
        assert "月亮居上，营造上下呼应" in prompt
        assert "深夜，晴朗" in prompt
        assert "唐代风格，意境深远" in prompt
    
    def test_generate_image_prompt_with_knowledge_points(self, prompt_builder, mock_poetry):
        """测试带知识点的图像提示词生成"""
        analysis = {
            "imagery_elements": ["月", "霜"],
            "visual_elements": {
                "月": "皎洁的月亮",
                "霜": "白色的霜花"
            },
            "emotion": "思乡",
            "emotion_description": "思乡情感",
            "scene_description": "月夜场景",
            "color_palette": ["银白"],
            "composition_suggestion": "居中构图",
            "time_and_weather": "夜晚",
            "dynasty_characteristics": "唐代风格"
        }
        
        knowledge_points = ["意象:月", "情感:思乡", "背景:唐代"]
        user_description = "强调月光的神秘感"
        
        prompt = prompt_builder._generate_image_prompt(
            poetry=mock_poetry,
            analysis=analysis,
            style=ImageStyle.GONGBI,
            generation_type=ImageGenerationType.KNOWLEDGE_FUSION,
            knowledge_points=knowledge_points,
            user_description=user_description
        )
        
        # 验证知识点和用户描述被包含
        assert "重点突出" in prompt
        assert "皎洁的月亮" in prompt  # 意象:月对应的视觉描述
        assert "强调思乡的情感表达" in prompt  # 情感:思乡
        assert "特别要求：强调月光的神秘感" in prompt
        assert "工笔画" in prompt
    
    def test_get_style_description(self, prompt_builder):
        """测试获取艺术风格描述"""
        assert prompt_builder._get_style_description(ImageStyle.INK_WASH) == "水墨画"
        assert prompt_builder._get_style_description(ImageStyle.GONGBI) == "工笔画"
        assert prompt_builder._get_style_description(ImageStyle.OIL_PAINTING) == "油画"
        assert prompt_builder._get_style_description(ImageStyle.WATERCOLOR) == "水彩画"
        assert prompt_builder._get_style_description(ImageStyle.MODERN_ILLUSTRATION) == "现代插画"
    
    def test_format_knowledge_points(self, prompt_builder):
        """测试格式化知识点描述"""
        analysis = {
            "visual_elements": {
                "月": "皎洁的月亮悬挂在夜空中"
            }
        }
        
        knowledge_points = ["意象:月", "情感:思乡", "背景:唐代", "其他知识点"]
        
        result = prompt_builder._format_knowledge_points(knowledge_points, analysis)
        
        # 验证格式化结果
        assert "皎洁的月亮悬挂在夜空中" in result  # 意象:月的视觉描述
        assert "强调思乡的情感表达" in result  # 情感:思乡
        assert "唐代" in result  # 背景:唐代
        assert "其他知识点" in result  # 普通知识点


@pytest.mark.unit
class TestRuleBasedAnalyzerIntegration:
    """规则引擎集成测试"""
    
    @pytest.fixture
    def mock_poetry(self):
        """模拟诗词对象"""
        poetry = Mock(spec=Poetry)
        poetry.id = uuid4()
        poetry.title = "静夜思"
        poetry.author = "李白"
        poetry.dynasty = "唐"
        poetry.content = "床前明月光，疑是地上霜。举头望明月，低头思故乡。"
        return poetry
    
    def test_rule_based_fallback(self, mock_poetry):
        """测试规则引擎后备方案"""
        analyzer = RuleBasedAnalyzer()
        result = analyzer.analyze(mock_poetry)
        
        # 验证规则引擎能正确分析
        assert "imagery_elements" in result
        assert "月" in result["imagery_elements"]
        assert result["emotion"] == "思乡"
        assert "visual_elements" in result
        assert "scene_description" in result


if __name__ == "__main__":
    pytest.main([__file__, "-v"])