"""
图像生成API密钥验证服务
验证用户是否配置了图像生成API密钥，并提供配置引导
"""
from typing import Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
import logging

from models import User, APIKey, ServiceProvider, FunctionType
from encryption_service import encryption_service

logger = logging.getLogger(__name__)


class ImageAPIKeyValidator:
    """图像生成API密钥验证器"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def validate_user_has_image_api_key(self, user: User) -> Tuple[bool, Optional[str], Optional[Dict[str, Any]]]:
        """
        验证用户是否配置了图像生成API密钥
        
        Args:
            user: 用户对象
            
        Returns:
            (has_key, provider, guidance_info)
            - has_key: 是否有激活的密钥
            - provider: 服务提供商名称
            - guidance_info: 配置引导信息（如果没有密钥）
        """
        try:
            # 查询用户激活的图像生成API密钥
            active_key = self.db.query(APIKey).filter(
                APIKey.user_id == user.id,
                APIKey.function_type == FunctionType.IMAGE_GENERATION,
                APIKey.is_active == True
            ).first()
            
            if active_key:
                return True, active_key.provider.value, None
            
            # 检查是否有未激活的密钥
            inactive_keys = self.db.query(APIKey).filter(
                APIKey.user_id == user.id,
                APIKey.function_type == FunctionType.IMAGE_GENERATION,
                APIKey.is_active == False
            ).all()
            
            # 生成配置引导信息
            guidance_info = self._generate_guidance_info(inactive_keys)
            
            return False, None, guidance_info
            
        except Exception as e:
            logger.error(f"Failed to validate API key for user {user.id}: {e}")
            return False, None, {
                "error": "验证API密钥时发生错误",
                "message": "请稍后重试或联系管理员"
            }
    
    def get_active_image_api_key(self, user: User) -> Optional[str]:
        """
        获取用户激活的图像生成API密钥（解密后）
        
        Args:
            user: 用户对象
            
        Returns:
            解密后的API密钥，如果没有则返回None
        """
        try:
            active_key = self.db.query(APIKey).filter(
                APIKey.user_id == user.id,
                APIKey.function_type == FunctionType.IMAGE_GENERATION,
                APIKey.is_active == True
            ).first()
            
            if not active_key:
                return None
            
            # 解密API密钥
            decrypted_key = encryption_service.decrypt(active_key.encrypted_key)
            return decrypted_key
            
        except Exception as e:
            logger.error(f"Failed to get API key for user {user.id}: {e}")
            return None
    
    def get_active_image_provider(self, user: User) -> Optional[ServiceProvider]:
        """
        获取用户激活的图像生成服务提供商
        
        Args:
            user: 用户对象
            
        Returns:
            服务提供商枚举，如果没有则返回None
        """
        try:
            active_key = self.db.query(APIKey).filter(
                APIKey.user_id == user.id,
                APIKey.function_type == FunctionType.IMAGE_GENERATION,
                APIKey.is_active == True
            ).first()
            
            return active_key.provider if active_key else None
            
        except Exception as e:
            logger.error(f"Failed to get provider for user {user.id}: {e}")
            return None
    
    def validate_api_key_for_generation(self, user: User) -> Tuple[str, ServiceProvider]:
        """
        验证并获取图像生成所需的API密钥信息
        
        Args:
            user: 用户对象
            
        Returns:
            (api_key, provider)
            
        Raises:
            HTTPException: 如果没有配置或激活API密钥
        """
        has_key, provider_name, guidance_info = self.validate_user_has_image_api_key(user)
        
        if not has_key:
            # 构建错误响应
            error_detail = {
                "error_code": "API_KEY_NOT_CONFIGURED",
                "message": "您还没有配置图像生成API密钥",
                "guidance": guidance_info
            }
            
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_detail
            )
        
        # 获取API密钥和提供商
        api_key = self.get_active_image_api_key(user)
        provider = self.get_active_image_provider(user)
        
        if not api_key or not provider:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={
                    "error_code": "API_KEY_RETRIEVAL_ERROR",
                    "message": "获取API密钥失败，请稍后重试"
                }
            )
        
        return api_key, provider
    
    def _generate_guidance_info(self, inactive_keys: list) -> Dict[str, Any]:
        """
        生成API密钥配置引导信息
        
        Args:
            inactive_keys: 未激活的密钥列表
            
        Returns:
            配置引导信息
        """
        guidance = {
            "title": "配置图像生成API密钥",
            "description": "要使用图像生成功能，您需要配置AI服务商的API密钥",
            "steps": [],
            "supported_providers": []
        }
        
        # 支持的服务商信息
        provider_info = {
            ServiceProvider.MODELSCOPE: {
                "name": "魔搭社区",
                "description": "阿里云魔搭社区提供的图像生成服务",
                "signup_url": "https://modelscope.cn/",
                "api_doc_url": "https://help.aliyun.com/zh/dashscope/",
                "features": ["中文友好", "多种艺术风格", "价格实惠"]
            },
            ServiceProvider.ZHIPU: {
                "name": "智谱AI",
                "description": "智谱AI提供的CogView图像生成服务",
                "signup_url": "https://open.bigmodel.cn/",
                "api_doc_url": "https://open.bigmodel.cn/dev/api#cogview",
                "features": ["高质量生成", "中文理解", "快速响应"]
            },
            ServiceProvider.OPENAI: {
                "name": "OpenAI",
                "description": "OpenAI提供的DALL-E图像生成服务",
                "signup_url": "https://platform.openai.com/",
                "api_doc_url": "https://platform.openai.com/docs/guides/images",
                "features": ["世界领先", "高质量", "图像编辑功能"]
            }
        }
        
        # 添加支持的服务商
        for provider, info in provider_info.items():
            guidance["supported_providers"].append({
                "provider": provider.value,
                "name": info["name"],
                "description": info["description"],
                "signup_url": info["signup_url"],
                "api_doc_url": info["api_doc_url"],
                "features": info["features"]
            })
        
        # 配置步骤
        if inactive_keys:
            # 有未激活的密钥
            guidance["steps"] = [
                {
                    "step": 1,
                    "title": "激活现有密钥",
                    "description": f"您已添加了{len(inactive_keys)}个图像生成API密钥，但尚未激活",
                    "action": "前往API密钥管理页面激活其中一个密钥",
                    "url": "/settings/api-keys"
                }
            ]
        else:
            # 没有任何密钥
            guidance["steps"] = [
                {
                    "step": 1,
                    "title": "选择服务商",
                    "description": "从支持的AI服务商中选择一个进行注册",
                    "action": "点击上方服务商链接进行注册"
                },
                {
                    "step": 2,
                    "title": "获取API密钥",
                    "description": "在服务商平台获取图像生成API密钥",
                    "action": "查看对应的API文档获取密钥"
                },
                {
                    "step": 3,
                    "title": "添加密钥",
                    "description": "在平台中添加并激活API密钥",
                    "action": "前往API密钥管理页面添加密钥",
                    "url": "/settings/api-keys"
                }
            ]
        
        return guidance


def require_image_api_key(db: Session, user: User) -> Tuple[str, ServiceProvider]:
    """
    依赖注入函数：要求用户配置图像生成API密钥
    
    Args:
        db: 数据库会话
        user: 当前用户
        
    Returns:
        (api_key, provider)
        
    Raises:
        HTTPException: 如果没有配置API密钥
    """
    validator = ImageAPIKeyValidator(db)
    return validator.validate_api_key_for_generation(user)


def get_user_image_api_info(db: Session, user: User) -> Dict[str, Any]:
    """
    获取用户图像生成API密钥配置信息
    
    Args:
        db: 数据库会话
        user: 用户对象
        
    Returns:
        API密钥配置信息
    """
    validator = ImageAPIKeyValidator(db)
    has_key, provider_name, guidance_info = validator.validate_user_has_image_api_key(user)
    
    return {
        "has_active_key": has_key,
        "provider": provider_name,
        "guidance": guidance_info
    }