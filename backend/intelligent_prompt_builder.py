"""
智能提示词构建服务
使用两阶段AI处理方案：
1. 阶段1: 使用文本生成AI深度分析诗词意境
2. 阶段2: 基于分析结果生成优化的图像提示词
当AI不可用时，自动降级到规则引擎
"""
from typing import Dict, Any, Optional, List
from sqlalchemy.orm import Session
import logging
import json
from models import (
    Poetry, APIKey, ServiceProvider, FunctionType,
    ImageStyle, ImageGenerationType
)
from ai_adapters import AIServiceAdapter, ModelScopeAdapter, ZhipuAdapter, OpenAIAdapter
from encryption_service import EncryptionService
from redis_client import redis_client
from image_cache_service import image_cache_service

logger = logging.getLogger(__name__)


class IntelligentPromptBuilder:
    """智能提示词构建器（基于AI分析）"""
    
    def __init__(self, db: Session):
        self.db = db
        self.encryption_service = EncryptionService()
        self.cache_ttl = 3600  # 缓存1小时
    
    def build_prompt(
        self,
        poetry: Poetry,
        generation_type: ImageGenerationType,
        user_description: Optional[str] = None,
        knowledge_points: Optional[List[str]] = None,
        style: ImageStyle = ImageStyle.INK_WASH,
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        构建图像生成提示词（两阶段处理）
        
        Args:
            poetry: 诗词对象
            generation_type: 生成类型
            user_description: 用户描述
            knowledge_points: 知识点列表
            style: 艺术风格
            user_id: 用户ID（用于获取API密钥）
            
        Returns:
            {
                "prompt": "最终图像生成提示词",
                "analysis": "意境分析结果",
                "imagery_elements": ["意象1", "意象2"],
                "emotion": "情感基调",
                "scene_description": "场景描述"
            }
        """
        # 阶段1: 深度分析诗词意境
        analysis = self._analyze_poetry_imagery(
            poetry, 
            user_description,
            user_id
        )
        
        # 阶段2: 基于分析结果生成图像提示词
        prompt = self._generate_image_prompt(
            poetry=poetry,
            analysis=analysis,
            style=style,
            generation_type=generation_type,
            knowledge_points=knowledge_points,
            user_description=user_description
        )
        
        return {
            "prompt": prompt,
            "analysis": analysis,
            "imagery_elements": analysis.get("imagery_elements", []),
            "emotion": analysis.get("emotion", ""),
            "scene_description": analysis.get("scene_description", "")
        }
    
    def _analyze_poetry_imagery(
        self,
        poetry: Poetry,
        user_description: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        阶段1: 使用AI深度分析诗词意境
        
        这一步使用文本生成AI（如GPT、Qwen等）来理解诗词的深层含义
        如果AI不可用或分析失败，自动降级到规则引擎
        """
        # 检查缓存（使用新的缓存服务）
        cached_analysis = image_cache_service.get_cached_analysis(
            str(poetry.id), user_description
        )
        if cached_analysis:
            logger.info(f"Using cached analysis for poetry {poetry.id}")
            return cached_analysis
        
        # 获取用户的文本生成API密钥
        api_key = None
        if user_id:
            api_key = self._get_active_text_generation_key(user_id)
        
        if not api_key:
            # 如果没有配置AI，使用规则引擎作为后备方案
            logger.info(f"No AI key found, using rule-based analysis for poetry {poetry.id}")
            return self._fallback_rule_based_analysis(poetry)
        
        # 构建意境分析提示词
        analysis_prompt = self._build_analysis_prompt(poetry, user_description)
        
        try:
            # 调用文本生成AI
            adapter = self._get_text_adapter(api_key)
            response = adapter.generate_text(
                prompt=analysis_prompt,
                temperature=0.3,  # 较低温度保证分析的准确性
                max_tokens=1000
            )
            
            # 解析JSON响应
            analysis = self._parse_analysis_response(response)
            
            # 验证必需字段
            required_fields = ["imagery_elements", "emotion", "scene_description"]
            if not all(field in analysis for field in required_fields):
                logger.warning("AI analysis missing required fields, using fallback")
                return self._fallback_rule_based_analysis(poetry)
            
            # 缓存分析结果（使用新的缓存服务）
            image_cache_service.cache_analysis_result(
                str(poetry.id), analysis, user_description
            )
            
            return analysis
            
        except Exception as e:
            logger.error(f"AI imagery analysis failed: {e}")
            # 失败时使用规则引擎
            return self._fallback_rule_based_analysis(poetry)
    
    def _build_analysis_prompt(
        self,
        poetry: Poetry,
        user_description: Optional[str] = None
    ) -> str:
        """构建意境分析提示词"""
        prompt = f"""请深入分析以下古诗词的意境，提供结构化的分析结果：

诗词信息：
- 标题：{poetry.title}
- 作者：{poetry.author}
- 朝代：{poetry.dynasty or "未知"}
- 内容：
{poetry.content}
"""
        
        if poetry.annotation:
            prompt += f"\n- 已有注释：{poetry.annotation}"
        
        if user_description:
            prompt += f"\n- 用户理解：{user_description}"
        
        prompt += """

请按以下JSON格式输出分析结果：
{
  "imagery_elements": ["意象1", "意象2", ...],
  "visual_elements": {
    "意象1": "详细的视觉描述",
    "意象2": "详细的视觉描述"
  },
  "emotion": "主要情感",
  "emotion_description": "情感的详细描述和氛围营造建议",
  "scene_description": "整体场景描述",
  "color_palette": ["主色调1", "主色调2"],
  "composition_suggestion": "构图建议",
  "time_and_weather": "时间和天气",
  "dynasty_characteristics": "朝代艺术特征"
}

注意：
1. 意象要具体，避免抽象概念
2. 视觉描述要详细，便于图像生成
3. 色彩和构图建议要符合诗词意境
4. 考虑朝代的艺术风格特点
"""
        
        return prompt
    
    def _parse_analysis_response(self, response: str) -> Dict[str, Any]:
        """解析AI分析响应"""
        try:
            # 尝试直接解析JSON
            return json.loads(response)
        except json.JSONDecodeError:
            # 如果不是纯JSON，尝试提取JSON部分
            import re
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            raise ValueError("Failed to parse AI response as JSON")
    
    def _generate_image_prompt(
        self,
        poetry: Poetry,
        analysis: Dict[str, Any],
        style: ImageStyle,
        generation_type: ImageGenerationType,
        knowledge_points: Optional[List[str]] = None,
        user_description: Optional[str] = None
    ) -> str:
        """
        阶段2: 基于意境分析生成图像提示词
        """
        # 获取风格描述
        style_description = self._get_style_description(style)
        
        # 构建图像生成提示词
        prompt_parts = []
        
        # 1. 基础风格和质量要求
        prompt_parts.append(f"创作一幅{style_description}的中国古典诗词意境图")
        
        # 2. 场景描述
        prompt_parts.append(f"场景：{analysis['scene_description']}")
        
        # 3. 具体意象（使用AI分析的视觉化描述）
        if "visual_elements" in analysis and analysis["visual_elements"]:
            visual_desc = []
            for imagery, description in analysis["visual_elements"].items():
                visual_desc.append(f"{imagery}：{description}")
            if visual_desc:
                prompt_parts.append("画面元素：" + "；".join(visual_desc))
        
        # 4. 情感氛围
        if "emotion_description" in analysis:
            prompt_parts.append(f"情感氛围：{analysis['emotion_description']}")
        
        # 5. 色彩方案
        if "color_palette" in analysis and analysis["color_palette"]:
            colors = "、".join(analysis["color_palette"])
            prompt_parts.append(f"色彩基调：{colors}")
        
        # 6. 构图建议
        if "composition_suggestion" in analysis:
            prompt_parts.append(f"构图：{analysis['composition_suggestion']}")
        
        # 7. 时间和天气
        if "time_and_weather" in analysis:
            prompt_parts.append(f"时间与天气：{analysis['time_and_weather']}")
        
        # 8. 朝代艺术特征
        if "dynasty_characteristics" in analysis:
            prompt_parts.append(f"艺术风格：{analysis['dynasty_characteristics']}")
        
        # 9. 用户描述（如果有）
        if user_description:
            prompt_parts.append(f"特别要求：{user_description}")
        
        # 10. 知识点融合
        if knowledge_points:
            kp_desc = self._format_knowledge_points(knowledge_points, analysis)
            if kp_desc:
                prompt_parts.append(f"重点突出：{kp_desc}")
        
        # 11. 质量要求
        prompt_parts.append("要求：画面构图精美，细节丰富，富有诗意，避免现代元素")
        
        # 组合成完整提示词
        final_prompt = "\n\n".join(prompt_parts)
        
        return final_prompt
    
    def _fallback_rule_based_analysis(self, poetry: Poetry) -> Dict[str, Any]:
        """
        后备方案：基于规则的意境分析
        当AI服务不可用时使用
        """
        from rule_based_analyzer import RuleBasedAnalyzer
        
        analyzer = RuleBasedAnalyzer()
        return analyzer.analyze(poetry)
    
    def _get_style_description(self, style: ImageStyle) -> str:
        """获取艺术风格描述"""
        style_map = {
            ImageStyle.INK_WASH: "水墨画",
            ImageStyle.GONGBI: "工笔画",
            ImageStyle.OIL_PAINTING: "油画",
            ImageStyle.MODERN_ILLUSTRATION: "现代插画",
            ImageStyle.WATERCOLOR: "水彩画"
        }
        return style_map.get(style, "中国画")
    
    def _format_knowledge_points(
        self,
        knowledge_points: List[str],
        analysis: Dict[str, Any]
    ) -> str:
        """格式化知识点描述"""
        descriptions = []
        for kp in knowledge_points:
            if ":" in kp:
                kp_type, kp_value = kp.split(":", 1)
                if kp_type == "意象" and kp_value in analysis.get("visual_elements", {}):
                    descriptions.append(analysis["visual_elements"][kp_value])
                elif kp_type == "情感":
                    descriptions.append(f"强调{kp_value}的情感表达")
                else:
                    descriptions.append(kp_value)
            else:
                descriptions.append(kp)
        
        return "；".join(descriptions)
    
    def _get_active_text_generation_key(self, user_id: str) -> Optional[APIKey]:
        """获取用户激活的文本生成API密钥"""
        return self.db.query(APIKey).filter(
            APIKey.user_id == user_id,
            APIKey.function_type == FunctionType.TEXT_GENERATION,
            APIKey.is_active == True
        ).first()
    
    def _get_text_adapter(self, api_key: APIKey) -> AIServiceAdapter:
        """获取文本生成适配器"""
        # 解密API密钥
        decrypted_key = self.encryption_service.decrypt(api_key.encrypted_key)
        
        # 根据服务商创建适配器
        adapter_map = {
            ServiceProvider.MODELSCOPE: ModelScopeAdapter,
            ServiceProvider.ZHIPU: ZhipuAdapter,
            ServiceProvider.OPENAI: OpenAIAdapter
        }
        
        adapter_class = adapter_map.get(api_key.provider)
        if not adapter_class:
            raise ValueError(f"Unsupported provider: {api_key.provider}")
        
        return adapter_class(decrypted_key)
    
    def _get_analysis_cache_key(
        self,
        poetry_id: str,
        user_description: Optional[str] = None
    ) -> str:
        """生成分析结果的缓存键"""
        import hashlib
        
        # 使用诗词ID和用户描述生成唯一键
        key_parts = [str(poetry_id)]
        if user_description:
            # 对用户描述进行哈希，避免键过长
            desc_hash = hashlib.md5(user_description.encode()).hexdigest()
            key_parts.append(desc_hash)
        
        return f"poetry_analysis:{':'.join(key_parts)}"
    
    def _get_cached_analysis(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """从缓存获取分析结果"""
        try:
            cached = redis_client.get(cache_key)
            if cached:
                return json.loads(cached)
        except Exception as e:
            logger.error(f"Failed to get cached analysis: {e}")
        return None
    
    def _cache_analysis(self, cache_key: str, analysis: Dict[str, Any]):
        """缓存分析结果"""
        try:
            redis_client.setex(
                cache_key,
                self.cache_ttl,
                json.dumps(analysis, ensure_ascii=False)
            )
        except Exception as e:
            logger.error(f"Failed to cache analysis: {e}")
