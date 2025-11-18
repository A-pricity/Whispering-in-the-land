"""
AI服务适配器模块
提供统一的AI服务调用接口，支持多服务商集成
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import logging
from uuid import UUID

logger = logging.getLogger(__name__)


class AIServiceAdapter(ABC):
    """AI服务适配器基类"""
    
    def __init__(self, api_key: str):
        """
        初始化适配器
        
        Args:
            api_key: API密钥
        """
        self.api_key = api_key
    
    @abstractmethod
    def generate_text(self, prompt: str, **kwargs) -> str:
        """
        文本生成
        
        Args:
            prompt: 提示词
            **kwargs: 其他参数
            
        Returns:
            生成的文本内容
        """
        pass
    
    @abstractmethod
    def generate_image(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """
        图像生成
        
        Args:
            prompt: 提示词
            **kwargs: 其他参数（如size, quality, style等）
            
        Returns:
            {
                "image_url": "https://...",
                "revised_prompt": "修订后的提示词（如果有）",
                "model": "使用的模型名称"
            }
        """
        pass
    
    def edit_image(
        self,
        image_url: str,
        prompt: str,
        mask_url: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        图像编辑（可选功能，不是所有服务商都支持）
        
        Args:
            image_url: 原始图像URL
            prompt: 编辑提示词
            mask_url: 遮罩图像URL（可选）
            **kwargs: 其他参数
            
        Returns:
            {
                "image_url": "https://...",
                "revised_prompt": "修订后的提示词",
                "model": "使用的模型名称"
            }
            
        Raises:
            NotImplementedError: 如果服务商不支持此功能
        """
        raise NotImplementedError(f"{self.get_provider_name()} does not support image editing")
    
    def create_variation(
        self,
        image_url: str,
        **kwargs
    ) -> Dict[str, Any]:
        """
        创建图像变体（可选功能，不是所有服务商都支持）
        
        Args:
            image_url: 原始图像URL
            **kwargs: 其他参数
            
        Returns:
            {
                "image_url": "https://...",
                "model": "使用的模型名称"
            }
            
        Raises:
            NotImplementedError: 如果服务商不支持此功能
        """
        raise NotImplementedError(f"{self.get_provider_name()} does not support image variations")
    
    @abstractmethod
    def validate_api_key(self) -> bool:
        """
        验证API密钥有效性
        
        Returns:
            密钥是否有效
        """
        pass
    
    def get_provider_name(self) -> str:
        """
        获取服务商名称
        
        Returns:
            服务商名称
        """
        return self.__class__.__name__.replace('Adapter', '').lower()


class ModelScopeAdapter(AIServiceAdapter):
    """魔搭服务适配器"""
    
    def __init__(self, api_key: str):
        super().__init__(api_key)
        # 延迟导入，避免未安装SDK时导入失败
        try:
            # 这里应该导入魔搭的SDK
            # from modelscope import ModelScopeClient
            # self.client = ModelScopeClient(api_key)
            logger.info("ModelScope adapter initialized")
        except ImportError:
            logger.warning("ModelScope SDK not installed")
    
    def generate_text(self, prompt: str, **kwargs) -> str:
        """
        使用魔搭生成文本
        
        Args:
            prompt: 提示词
            **kwargs: 其他参数（如model, temperature等）
            
        Returns:
            生成的文本
        """
        try:
            import requests
            
            logger.info(f"ModelScope text generation called with prompt length: {len(prompt)}")
            
            # 调用 ModelScope 推理 API
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            data = {
                "model": kwargs.get('model', 'Qwen/Qwen2.5-72B-Instruct'),
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": kwargs.get('max_tokens', 2000),
                "temperature": kwargs.get('temperature', 0.7)
            }
            
            response = requests.post(
                "https://api-inference.modelscope.cn/v1/chat/completions",
                headers=headers,
                json=data,
                timeout=120
            )
            
            if response.status_code != 200:
                raise Exception(f"API returned status {response.status_code}: {response.text}")
            
            result = response.json()
            
            # 标准 OpenAI 格式响应
            if 'choices' in result and len(result['choices']) > 0:
                return result['choices'][0]['message']['content']
            else:
                raise Exception(f"Unexpected response format: {result}")
            
        except Exception as e:
            logger.error(f"ModelScope text generation failed: {e}")
            raise AIServiceException(
                message=str(e),
                provider="modelscope",
                error_code="AI_SERVICE_ERROR"
            )
    
    def generate_image(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """
        使用魔搭生成图像
        
        Args:
            prompt: 提示词
            **kwargs: 其他参数
                - model: 模型ID（默认从环境变量MODELSCOPE_MODEL_ID读取，默认: MusePublic/489_ckpt_FLUX_1）
                - checkpoint: 模型checkpoint（默认从环境变量MODELSCOPE_CHECKPOINT读取，默认: Qwen_Image_v1）
                - negative_prompt: 负面提示词
                - size: 图像尺寸（如: "1024x1024", "512x512"）
                - num_inference_steps: 推理步数（默认: 50）
                - guidance_scale: 引导系数（默认: 7.5）
                - seed: 随机种子
            
        Returns:
            {
                "image_url": "https://...",
                "revised_prompt": "原始提示词",
                "model": "使用的模型名称"
            }
        """
        try:
            import requests
            import time
            
            logger.info(f"ModelScope image generation called with prompt: {prompt[:100]}...")
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            # 魔搭图像生成API参数
            # 从环境变量读取默认模型ID
            import os
            default_model = os.getenv('MODELSCOPE_MODEL_ID', 'MusePublic/489_ckpt_FLUX_1')
            
            request_data = {
                "model": kwargs.get('model', default_model),
                "prompt": prompt
            }
            
            # 添加可选参数
            if 'negative_prompt' in kwargs and kwargs['negative_prompt']:
                request_data['negative_prompt'] = kwargs['negative_prompt']
            
            # 添加checkpoint参数（如果指定）
            if 'checkpoint' in kwargs and kwargs['checkpoint']:
                request_data['checkpoint'] = kwargs['checkpoint']
            
            # 添加其他可选参数
            if 'size' in kwargs and kwargs['size']:
                request_data['size'] = kwargs['size']
            
            if 'num_inference_steps' in kwargs and kwargs['num_inference_steps']:
                request_data['num_inference_steps'] = kwargs['num_inference_steps']
            
            if 'guidance_scale' in kwargs and kwargs['guidance_scale']:
                request_data['guidance_scale'] = kwargs['guidance_scale']
            
            if 'seed' in kwargs and kwargs['seed']:
                request_data['seed'] = kwargs['seed']
            
            response = requests.post(
                "https://api-inference.modelscope.cn/v1/images/generations",
                headers=headers,
                json=request_data,
                timeout=120
            )
            
            if response.status_code != 200:
                error_msg = f"API returned status {response.status_code}: {response.text}"
                logger.error(f"ModelScope API error: {error_msg}")
                raise Exception(error_msg)
            
            result = response.json()
            
            # 检查响应格式（魔搭格式：{"images": [{"url": "..."}], "request_id": "..."}）
            if result.get('images') and len(result['images']) > 0:
                image_url = result['images'][0]['url']
                
                logger.info(f"ModelScope image generated successfully: {image_url}")
                return {
                    "image_url": image_url,
                    "revised_prompt": prompt,
                    "model": request_data['model']
                }
            else:
                error_msg = f"Unexpected response format: {result}"
                logger.error(f"ModelScope response error: {error_msg}")
                raise Exception(error_msg)
                
        except requests.exceptions.Timeout:
            logger.error("ModelScope image generation timeout")
            raise AIServiceException(
                message="图像生成请求超时，请稍后重试",
                provider="modelscope",
                error_code="TIMEOUT_ERROR"
            )
        except requests.exceptions.RequestException as e:
            logger.error(f"ModelScope network error: {e}")
            raise AIServiceException(
                message=f"网络请求失败: {str(e)}",
                provider="modelscope",
                error_code="NETWORK_ERROR"
            )
        except Exception as e:
            logger.error(f"ModelScope image generation failed: {e}")
            raise AIServiceException(
                message=str(e),
                provider="modelscope",
                error_code="IMAGE_GENERATION_ERROR"
            )
    
    def validate_api_key(self) -> bool:
        """验证魔搭API密钥"""
        try:
            # 实际实现应该调用魔搭API验证
            # response = self.client.validate_key()
            # return response.is_valid
            
            logger.info("ModelScope API key validation called")
            return True  # 临时返回True，实际应该调用API验证
        except Exception as e:
            logger.error(f"ModelScope API key validation failed: {e}")
            return False


class ZhipuAdapter(AIServiceAdapter):
    """智谱服务适配器"""
    
    def __init__(self, api_key: str):
        super().__init__(api_key)
        try:
            # 导入智谱SDK
            # from zhipuai import ZhipuAI
            # self.client = ZhipuAI(api_key=api_key)
            logger.info("Zhipu adapter initialized")
        except ImportError:
            logger.warning("Zhipu SDK not installed")
    
    def generate_text(self, prompt: str, **kwargs) -> str:
        """
        使用智谱生成文本
        
        Args:
            prompt: 提示词
            **kwargs: 其他参数
            
        Returns:
            生成的文本
        """
        try:
            import requests
            
            logger.info(f"Zhipu text generation called with prompt length: {len(prompt)}")
            
            # 调用智谱 API
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            data = {
                "model": kwargs.get('model', 'glm-4'),
                "messages": [{"role": "user", "content": prompt}],
                "temperature": kwargs.get('temperature', 0.7),
                "max_tokens": kwargs.get('max_tokens', 2000)
            }
            
            response = requests.post(
                "https://open.bigmodel.cn/api/paas/v4/chat/completions",
                headers=headers,
                json=data,
                timeout=120
            )
            
            if response.status_code != 200:
                raise Exception(f"API returned status {response.status_code}: {response.text}")
            
            result = response.json()
            return result['choices'][0]['message']['content']
            
        except Exception as e:
            logger.error(f"Zhipu text generation failed: {e}")
            raise AIServiceException(
                message=str(e),
                provider="zhipu",
                error_code="AI_SERVICE_ERROR"
            )
    
    def generate_image(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """
        使用智谱CogView生成图像
        
        Args:
            prompt: 提示词
            **kwargs: 其他参数
                - model: 模型名称（默认: cogview-3）
                - size: 图像尺寸（默认: 1024x1024）
                - quality: 图像质量（standard/hd）
                - style: 艺术风格
            
        Returns:
            {
                "image_url": "https://...",
                "revised_prompt": "原始提示词",
                "model": "使用的模型名称"
            }
        """
        try:
            import requests
            
            logger.info(f"Zhipu image generation called with prompt: {prompt[:100]}...")
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            # 智谱图像生成API参数
            model = kwargs.get('model', 'cogview-3')
            size = kwargs.get('size', '1024x1024')
            
            data = {
                "model": model,
                "prompt": prompt
            }
            
            # 添加可选参数
            if 'quality' in kwargs:
                data['quality'] = kwargs['quality']
            if 'style' in kwargs:
                data['style'] = kwargs['style']
            if 'size' in kwargs:
                data['size'] = size
            
            # 调用智谱图像生成API
            response = requests.post(
                "https://open.bigmodel.cn/api/paas/v4/images/generations",
                headers=headers,
                json=data,
                timeout=120
            )
            
            if response.status_code != 200:
                error_msg = f"API returned status {response.status_code}: {response.text}"
                logger.error(f"Zhipu API error: {error_msg}")
                raise Exception(error_msg)
            
            result = response.json()
            
            # 检查响应格式
            if 'data' in result and len(result['data']) > 0:
                image_url = result['data'][0]['url']
                logger.info(f"Zhipu image generated successfully: {image_url}")
                return {
                    "image_url": image_url,
                    "revised_prompt": prompt,
                    "model": model
                }
            else:
                error_msg = f"Unexpected response format: {result}"
                logger.error(f"Zhipu response error: {error_msg}")
                raise Exception(error_msg)
                
        except requests.exceptions.Timeout:
            logger.error("Zhipu image generation timeout")
            raise AIServiceException(
                message="图像生成请求超时，请稍后重试",
                provider="zhipu",
                error_code="TIMEOUT_ERROR"
            )
        except requests.exceptions.RequestException as e:
            logger.error(f"Zhipu network error: {e}")
            raise AIServiceException(
                message=f"网络请求失败: {str(e)}",
                provider="zhipu",
                error_code="NETWORK_ERROR"
            )
        except Exception as e:
            logger.error(f"Zhipu image generation failed: {e}")
            raise AIServiceException(
                message=str(e),
                provider="zhipu",
                error_code="IMAGE_GENERATION_ERROR"
            )
    
    def validate_api_key(self) -> bool:
        """验证智谱API密钥"""
        try:
            # 实际实现应该调用智谱API验证
            logger.info("Zhipu API key validation called")
            return True  # 临时返回True
        except Exception as e:
            logger.error(f"Zhipu API key validation failed: {e}")
            return False


class OpenAIAdapter(AIServiceAdapter):
    """OpenAI服务适配器"""
    
    def __init__(self, api_key: str):
        super().__init__(api_key)
        try:
            # 导入OpenAI SDK
            # from openai import OpenAI
            # self.client = OpenAI(api_key=api_key)
            logger.info("OpenAI adapter initialized")
        except ImportError:
            logger.warning("OpenAI SDK not installed")
    
    def generate_text(self, prompt: str, **kwargs) -> str:
        """
        使用OpenAI生成文本
        
        Args:
            prompt: 提示词
            **kwargs: 其他参数
            
        Returns:
            生成的文本
        """
        try:
            import requests
            
            logger.info(f"OpenAI text generation called with prompt length: {len(prompt)}")
            
            # 调用 OpenAI API
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            data = {
                "model": kwargs.get('model', 'gpt-3.5-turbo'),
                "messages": [{"role": "user", "content": prompt}],
                "temperature": kwargs.get('temperature', 0.7),
                "max_tokens": kwargs.get('max_tokens', 2000)
            }
            
            response = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json=data,
                timeout=120
            )
            
            if response.status_code != 200:
                raise Exception(f"API returned status {response.status_code}: {response.text}")
            
            result = response.json()
            return result['choices'][0]['message']['content']
            
        except Exception as e:
            logger.error(f"OpenAI text generation failed: {e}")
            raise AIServiceException(
                message=str(e),
                provider="openai",
                error_code="AI_SERVICE_ERROR"
            )
    
    def generate_image(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """
        使用OpenAI DALL-E生成图像
        
        Args:
            prompt: 提示词
            **kwargs: 其他参数
                - model: 模型名称（默认: dall-e-3）
                - size: 图像尺寸（默认: 1024x1024）
                - quality: 图像质量（standard/hd）
                - style: 艺术风格（vivid/natural）
            
        Returns:
            {
                "image_url": "https://...",
                "revised_prompt": "修订后的提示词",
                "model": "使用的模型名称"
            }
        """
        try:
            import requests
            
            logger.info(f"OpenAI image generation called with prompt: {prompt[:100]}...")
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            # OpenAI图像生成API参数
            model = kwargs.get('model', 'dall-e-3')
            size = kwargs.get('size', '1024x1024')
            quality = kwargs.get('quality', 'standard')
            
            data = {
                "model": model,
                "prompt": prompt,
                "size": size,
                "quality": quality,
                "n": 1
            }
            
            # DALL-E 3支持style参数
            if model == 'dall-e-3' and 'style' in kwargs:
                data['style'] = kwargs['style']
            
            # 调用OpenAI图像生成API
            response = requests.post(
                "https://api.openai.com/v1/images/generations",
                headers=headers,
                json=data,
                timeout=120
            )
            
            if response.status_code != 200:
                error_msg = f"API returned status {response.status_code}: {response.text}"
                logger.error(f"OpenAI API error: {error_msg}")
                raise Exception(error_msg)
            
            result = response.json()
            
            # 检查响应格式
            if 'data' in result and len(result['data']) > 0:
                image_data = result['data'][0]
                image_url = image_data['url']
                revised_prompt = image_data.get('revised_prompt', prompt)
                logger.info(f"OpenAI image generated successfully: {image_url}")
                return {
                    "image_url": image_url,
                    "revised_prompt": revised_prompt,
                    "model": model
                }
            else:
                error_msg = f"Unexpected response format: {result}"
                logger.error(f"OpenAI response error: {error_msg}")
                raise Exception(error_msg)
                
        except requests.exceptions.Timeout:
            logger.error("OpenAI image generation timeout")
            raise AIServiceException(
                message="图像生成请求超时，请稍后重试",
                provider="openai",
                error_code="TIMEOUT_ERROR"
            )
        except requests.exceptions.RequestException as e:
            logger.error(f"OpenAI network error: {e}")
            raise AIServiceException(
                message=f"网络请求失败: {str(e)}",
                provider="openai",
                error_code="NETWORK_ERROR"
            )
        except Exception as e:
            logger.error(f"OpenAI image generation failed: {e}")
            raise AIServiceException(
                message=str(e),
                provider="openai",
                error_code="IMAGE_GENERATION_ERROR"
            )
    
    def edit_image(
        self,
        image_url: str,
        prompt: str,
        mask_url: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        使用OpenAI DALL-E编辑图像
        
        Args:
            image_url: 原始图像URL
            prompt: 编辑提示词
            mask_url: 遮罩图像URL（可选）
            **kwargs: 其他参数
                - size: 图像尺寸（默认: 1024x1024）
            
        Returns:
            {
                "image_url": "https://...",
                "revised_prompt": "编辑提示词",
                "model": "dall-e-2"
            }
        """
        try:
            import requests
            import io
            from PIL import Image
            
            logger.info(f"OpenAI image editing called with prompt: {prompt[:100]}...")
            
            # 下载原始图像
            image_response = requests.get(image_url, timeout=30)
            image_response.raise_for_status()
            image_file = io.BytesIO(image_response.content)
            
            # 准备multipart/form-data请求
            files = {
                'image': ('image.png', image_file, 'image/png'),
                'prompt': (None, prompt),
                'size': (None, kwargs.get('size', '1024x1024')),
                'n': (None, '1')
            }
            
            # 如果有遮罩，添加遮罩
            if mask_url:
                mask_response = requests.get(mask_url, timeout=30)
                mask_response.raise_for_status()
                mask_file = io.BytesIO(mask_response.content)
                files['mask'] = ('mask.png', mask_file, 'image/png')
            
            headers = {
                "Authorization": f"Bearer {self.api_key}"
            }
            
            # 调用OpenAI图像编辑API（DALL-E 2）
            response = requests.post(
                "https://api.openai.com/v1/images/edits",
                headers=headers,
                files=files,
                timeout=120
            )
            
            if response.status_code != 200:
                error_msg = f"API returned status {response.status_code}: {response.text}"
                logger.error(f"OpenAI edit API error: {error_msg}")
                raise Exception(error_msg)
            
            result = response.json()
            
            # 检查响应格式
            if 'data' in result and len(result['data']) > 0:
                image_url = result['data'][0]['url']
                logger.info(f"OpenAI image edited successfully: {image_url}")
                return {
                    "image_url": image_url,
                    "revised_prompt": prompt,
                    "model": "dall-e-2"
                }
            else:
                error_msg = f"Unexpected response format: {result}"
                logger.error(f"OpenAI edit response error: {error_msg}")
                raise Exception(error_msg)
                
        except requests.exceptions.Timeout:
            logger.error("OpenAI image editing timeout")
            raise AIServiceException(
                message="图像编辑请求超时，请稍后重试",
                provider="openai",
                error_code="TIMEOUT_ERROR"
            )
        except requests.exceptions.RequestException as e:
            logger.error(f"OpenAI edit network error: {e}")
            raise AIServiceException(
                message=f"网络请求失败: {str(e)}",
                provider="openai",
                error_code="NETWORK_ERROR"
            )
        except Exception as e:
            logger.error(f"OpenAI image editing failed: {e}")
            raise AIServiceException(
                message=str(e),
                provider="openai",
                error_code="IMAGE_EDIT_ERROR"
            )
    
    def create_variation(
        self,
        image_url: str,
        **kwargs
    ) -> Dict[str, Any]:
        """
        使用OpenAI DALL-E创建图像变体
        
        Args:
            image_url: 原始图像URL
            **kwargs: 其他参数
                - size: 图像尺寸（默认: 1024x1024）
                - n: 生成数量（默认: 1）
            
        Returns:
            {
                "image_url": "https://...",
                "model": "dall-e-2"
            }
        """
        try:
            import requests
            import io
            
            logger.info(f"OpenAI image variation called for image: {image_url}")
            
            # 下载原始图像
            image_response = requests.get(image_url, timeout=30)
            image_response.raise_for_status()
            image_file = io.BytesIO(image_response.content)
            
            # 准备multipart/form-data请求
            files = {
                'image': ('image.png', image_file, 'image/png'),
                'size': (None, kwargs.get('size', '1024x1024')),
                'n': (None, str(kwargs.get('n', 1)))
            }
            
            headers = {
                "Authorization": f"Bearer {self.api_key}"
            }
            
            # 调用OpenAI图像变体API（DALL-E 2）
            response = requests.post(
                "https://api.openai.com/v1/images/variations",
                headers=headers,
                files=files,
                timeout=120
            )
            
            if response.status_code != 200:
                error_msg = f"API returned status {response.status_code}: {response.text}"
                logger.error(f"OpenAI variation API error: {error_msg}")
                raise Exception(error_msg)
            
            result = response.json()
            
            # 检查响应格式
            if 'data' in result and len(result['data']) > 0:
                image_url = result['data'][0]['url']
                logger.info(f"OpenAI image variation created successfully: {image_url}")
                return {
                    "image_url": image_url,
                    "model": "dall-e-2"
                }
            else:
                error_msg = f"Unexpected response format: {result}"
                logger.error(f"OpenAI variation response error: {error_msg}")
                raise Exception(error_msg)
                
        except requests.exceptions.Timeout:
            logger.error("OpenAI image variation timeout")
            raise AIServiceException(
                message="图像变体请求超时，请稍后重试",
                provider="openai",
                error_code="TIMEOUT_ERROR"
            )
        except requests.exceptions.RequestException as e:
            logger.error(f"OpenAI variation network error: {e}")
            raise AIServiceException(
                message=f"网络请求失败: {str(e)}",
                provider="openai",
                error_code="NETWORK_ERROR"
            )
        except Exception as e:
            logger.error(f"OpenAI image variation failed: {e}")
            raise AIServiceException(
                message=str(e),
                provider="openai",
                error_code="IMAGE_VARIATION_ERROR"
            )
    
    def validate_api_key(self) -> bool:
        """验证OpenAI API密钥"""
        try:
            # 实际实现应该调用OpenAI API验证
            logger.info("OpenAI API key validation called")
            return True  # 临时返回True
        except Exception as e:
            logger.error(f"OpenAI API key validation failed: {e}")
            return False


class AIServiceException(Exception):
    """AI服务异常"""
    
    def __init__(self, message: str, provider: str, error_code: str = "AI_SERVICE_ERROR"):
        self.message = message
        self.provider = provider
        self.error_code = error_code
        super().__init__(self.message)


class AIServiceFactory:
    """AI服务适配器工厂"""
    
    _adapters: Dict[str, type] = {
        "modelscope": ModelScopeAdapter,
        "zhipu": ZhipuAdapter,
        "openai": OpenAIAdapter
    }
    
    @classmethod
    def create_adapter(cls, provider: str, api_key: str) -> AIServiceAdapter:
        """
        根据服务商创建适配器实例
        
        Args:
            provider: 服务商名称
            api_key: API密钥
            
        Returns:
            适配器实例
            
        Raises:
            ValueError: 不支持的服务商
        """
        adapter_class = cls._adapters.get(provider.lower())
        if not adapter_class:
            raise ValueError(f"Unsupported provider: {provider}")
        
        logger.info(f"Creating adapter for provider: {provider}")
        return adapter_class(api_key)
    
    @classmethod
    def register_adapter(cls, provider: str, adapter_class: type):
        """
        注册新的适配器
        
        Args:
            provider: 服务商名称
            adapter_class: 适配器类
        """
        if not issubclass(adapter_class, AIServiceAdapter):
            raise ValueError("Adapter class must inherit from AIServiceAdapter")
        
        cls._adapters[provider.lower()] = adapter_class
        logger.info(f"Registered new adapter for provider: {provider}")
    
    @classmethod
    def get_supported_providers(cls) -> list:
        """
        获取支持的服务商列表
        
        Returns:
            服务商名称列表
        """
        return list(cls._adapters.keys())
