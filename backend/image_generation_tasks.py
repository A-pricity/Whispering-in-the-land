"""
诗词意境图像生成异步任务
"""
from celery import Task
from celery.exceptions import Retry
from typing import Dict, Any, Optional
import logging
import time
import traceback
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import text

from tasks import celery_app
from database import get_db
from models import (
    ImageGenerationTask, PoetryImage, Poetry, User, APIKey,
    TaskStatus, ServiceProvider, FunctionType,
    ImageStyle, ImageSize, ImageQuality, ImageGenerationType,
    RegenerationMode, RefinementType
)
from websocket_manager import manager
from ai_adapters import AIServiceFactory
from intelligent_prompt_builder import IntelligentPromptBuilder
from encryption_service import EncryptionService
from image_cache_service import image_cache_service

logger = logging.getLogger(__name__)


class ImageGenerationTaskBase(Task):
    """图像生成任务基类"""
    
    # 任务重试配置
    autoretry_for = (Exception,)
    retry_kwargs = {'max_retries': 3, 'countdown': 60}
    retry_backoff = True
    retry_backoff_max = 600  # 最大重试间隔10分钟
    retry_jitter = True
    
    def __init__(self):
        self.encryption_service = EncryptionService()
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """任务失败回调"""
        try:
            logger.error(f"Image generation task {task_id} failed: {exc}")
            logger.error(f"Traceback: {einfo}")
            
            # 获取数据库会话
            db = next(get_db())
            
            try:
                # 更新任务状态
                task = db.query(ImageGenerationTask).filter(
                    ImageGenerationTask.celery_task_id == task_id
                ).first()
                
                if task:
                    task.status = TaskStatus.FAILED
                    task.error_message = str(exc)
                    task.completed_at = db.execute(text("SELECT NOW()")).scalar()
                    db.commit()
                    
                    # 更新任务状态缓存
                    image_cache_service.cache_task_status(
                        task_id,
                        status=TaskStatus.FAILED.value,
                        progress=100,
                        error_message=str(exc)
                    )
                    
                    # 发送WebSocket通知
                    self._send_websocket_notification(
                        user_id=str(task.user_id),
                        message={
                            "type": "image_generation_failed",
                            "task_id": task_id,
                            "error": str(exc),
                            "poetry_id": str(task.poetry_id),
                            "timestamp": time.time()
                        }
                    )
                    
                    logger.info(f"Updated task {task_id} status to FAILED")
                
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Error in failure callback: {e}")
    
    def on_success(self, retval, task_id, args, kwargs):
        """任务成功回调"""
        try:
            logger.info(f"Image generation task {task_id} completed successfully")
            
            # 获取数据库会话
            db = next(get_db())
            
            try:
                # 更新任务状态
                task = db.query(ImageGenerationTask).filter(
                    ImageGenerationTask.celery_task_id == task_id
                ).first()
                
                if task:
                    task.status = TaskStatus.COMPLETED
                    task.completed_at = db.execute(text("SELECT NOW()")).scalar()
                    db.commit()
                    
                    # 更新任务状态缓存
                    image_cache_service.cache_task_status(
                        task_id,
                        status=TaskStatus.COMPLETED.value,
                        progress=100,
                        result_data={
                            "image_id": str(task.result_image_id) if task.result_image_id else None
                        }
                    )
                    
                    # 使用户图像列表缓存失效
                    image_cache_service.invalidate_user_image_list(str(task.user_id))
                    
                    # 触发成就检查
                    try:
                        from achievement_service import trigger_achievement_check, AchievementService
                        import asyncio
                        
                        # 创建事件循环（如果需要）
                        try:
                            loop = asyncio.get_event_loop()
                        except RuntimeError:
                            loop = asyncio.new_event_loop()
                            asyncio.set_event_loop(loop)
                        
                        # 触发成就检查
                        if loop.is_running():
                            asyncio.create_task(
                                trigger_achievement_check(
                                    db,
                                    task.user_id,
                                    AchievementService.EVENT_IMAGE_GENERATED
                                )
                            )
                        else:
                            loop.run_until_complete(
                                trigger_achievement_check(
                                    db,
                                    task.user_id,
                                    AchievementService.EVENT_IMAGE_GENERATED
                                )
                            )
                        
                        logger.info(f"Achievement check triggered for user {task.user_id} after image generation")
                    except Exception as achievement_error:
                        # 成就检查失败不影响主流程
                        logger.error(f"Failed to trigger achievement check: {achievement_error}")
                    
                    # 发送WebSocket通知
                    self._send_websocket_notification(
                        user_id=str(task.user_id),
                        message={
                            "type": "image_generation_completed",
                            "task_id": task_id,
                            "result_image_id": str(task.result_image_id) if task.result_image_id else None,
                            "poetry_id": str(task.poetry_id),
                            "timestamp": time.time()
                        }
                    )
                    
                    logger.info(f"Updated task {task_id} status to COMPLETED")
                
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Error in success callback: {e}")
    
    def on_retry(self, exc, task_id, args, kwargs, einfo):
        """任务重试回调"""
        try:
            logger.warning(f"Image generation task {task_id} retrying: {exc}")
            
            # 发送WebSocket通知
            db = next(get_db())
            try:
                task = db.query(ImageGenerationTask).filter(
                    ImageGenerationTask.celery_task_id == task_id
                ).first()
                
                if task:
                    self._send_websocket_notification(
                        user_id=str(task.user_id),
                        message={
                            "type": "image_generation_retry",
                            "task_id": task_id,
                            "retry_count": self.request.retries,
                            "max_retries": self.max_retries,
                            "error": str(exc),
                            "timestamp": time.time()
                        }
                    )
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Error in retry callback: {e}")
    
    def _send_websocket_notification(self, user_id: str, message: Dict[str, Any]):
        """发送WebSocket通知"""
        try:
            # 使用异步方式发送通知，避免阻塞任务
            import asyncio
            
            # 创建新的事件循环（如果当前线程没有）
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            # 发送通知
            if loop.is_running():
                # 如果循环正在运行，创建任务
                asyncio.create_task(manager.send_personal_message(message, user_id))
            else:
                # 如果循环未运行，直接运行
                loop.run_until_complete(manager.send_personal_message(message, user_id))
                
        except Exception as e:
            logger.error(f"Failed to send WebSocket notification: {e}")
    
    def _send_progress_update(
        self,
        task_id: str,
        user_id: str,
        progress: int,
        status: str,
        message: str = ""
    ):
        """发送进度更新"""
        try:
            # 更新Celery任务状态
            self.update_state(
                task_id=task_id,
                state='PROGRESS',
                meta={
                    'progress': progress,
                    'status': status,
                    'message': message
                }
            )
            
            # 更新任务状态缓存
            image_cache_service.cache_task_status(
                task_id,
                status=status,
                progress=progress
            )
            
            # 发送WebSocket通知
            self._send_websocket_notification(
                user_id=user_id,
                message={
                    "type": "image_generation_progress",
                    "task_id": task_id,
                    "progress": progress,
                    "status": status,
                    "message": message,
                    "timestamp": time.time()
                }
            )
            
        except Exception as e:
            logger.error(f"Failed to send progress update: {e}")
    
    def _get_active_image_generation_key(self, db: Session, user_id: UUID) -> Optional[APIKey]:
        """获取用户激活的图像生成API密钥"""
        return db.query(APIKey).filter(
            APIKey.user_id == user_id,
            APIKey.function_type == FunctionType.IMAGE_GENERATION,
            APIKey.is_active == True
        ).first()
    
    def _create_ai_adapter(self, api_key: APIKey):
        """创建AI服务适配器"""
        # 解密API密钥
        decrypted_key = self.encryption_service.decrypt(api_key.encrypted_key)
        
        # 创建适配器
        return AIServiceFactory.create_adapter(
            provider=api_key.provider.value,
            api_key=decrypted_key
        )
    
    def _save_image_result(
        self,
        db: Session,
        task: ImageGenerationTask,
        image_url: str,
        model_name: str,
        generation_time: float,
        parent_image: Optional[PoetryImage] = None
    ) -> PoetryImage:
        """保存图像生成结果"""
        try:
            # 计算版本号
            version = 1
            if parent_image:
                # 查找同一根图像的最大版本号
                max_version = db.query(PoetryImage).filter(
                    PoetryImage.parent_image_id == parent_image.id
                ).count()
                version = max_version + 1
            
            # 创建图像记录
            poetry_image = PoetryImage(
                poetry_id=task.poetry_id,
                user_id=task.user_id,
                image_url=image_url,
                generation_type=task.generation_type,
                prompt=task.prompt,
                user_description=task.user_description,
                style=task.style,
                size=task.size,
                quality=task.quality,
                knowledge_points=task.knowledge_points,
                provider=task.provider,
                model_name=model_name,
                parent_image_id=parent_image.id if parent_image else None,
                version=version,
                generation_time=generation_time
            )
            
            db.add(poetry_image)
            db.flush()  # 获取ID
            
            # 更新任务结果
            task.result_image_id = poetry_image.id
            
            db.commit()
            
            # 缓存图像URL
            image_cache_service.cache_image_url(
                str(poetry_image.id),
                image_url
            )
            
            logger.info(f"Saved image result: {poetry_image.id}")
            return poetry_image
            
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to save image result: {e}")
            raise


# 注册基类到Celery
celery_app.Task = ImageGenerationTaskBase


@celery_app.task(bind=True, base=ImageGenerationTaskBase, name='generate_poetry_image')
def generate_poetry_image_task(self, task_id: str):
    """
    诗词意境图像生成任务
    
    Args:
        task_id: 图像生成任务ID
    """
    db = next(get_db())
    start_time = time.time()
    
    try:
        logger.info(f"Starting image generation task: {task_id}")
        
        # 获取任务信息
        task = db.query(ImageGenerationTask).filter(
            ImageGenerationTask.id == task_id
        ).first()
        
        if not task:
            raise ValueError(f"Task not found: {task_id}")
        
        # 更新任务状态为处理中
        task.status = TaskStatus.PROCESSING
        task.started_at = db.execute(text("SELECT NOW()")).scalar()
        db.commit()
        
        # 发送开始通知
        self._send_progress_update(
            task_id=self.request.id,
            user_id=str(task.user_id),
            progress=10,
            status="starting",
            message="开始生成图像..."
        )
        
        # 获取诗词信息
        poetry = db.query(Poetry).filter(Poetry.id == task.poetry_id).first()
        if not poetry:
            raise ValueError(f"Poetry not found: {task.poetry_id}")
        
        # 获取用户API密钥
        api_key = self._get_active_image_generation_key(db, task.user_id)
        if not api_key:
            raise ValueError("未配置图像生成API密钥，请先在设置中配置")
        
        # 发送提示词构建进度
        self._send_progress_update(
            task_id=self.request.id,
            user_id=str(task.user_id),
            progress=30,
            status="building_prompt",
            message="构建图像生成提示词..."
        )
        
        # 构建智能提示词
        prompt_builder = IntelligentPromptBuilder(db)
        prompt_result = prompt_builder.build_prompt(
            poetry=poetry,
            generation_type=task.generation_type,
            user_description=task.user_description,
            knowledge_points=task.knowledge_points,
            style=task.style,
            user_id=str(task.user_id)
        )
        
        # 更新任务的提示词（如果AI优化了）
        if prompt_result["prompt"] != task.prompt:
            task.prompt = prompt_result["prompt"]
            db.commit()
        
        # 发送AI调用进度
        self._send_progress_update(
            task_id=self.request.id,
            user_id=str(task.user_id),
            progress=50,
            status="generating",
            message="调用AI服务生成图像..."
        )
        
        # 创建AI适配器并生成图像
        adapter = self._create_ai_adapter(api_key)
        
        # 准备生成参数
        generation_params = _build_generation_params(task, api_key.provider)
        
        # 调用AI生成图像
        result = adapter.generate_image(
            prompt=task.prompt,
            **generation_params
        )
        
        # 发送保存结果进度
        self._send_progress_update(
            task_id=self.request.id,
            user_id=str(task.user_id),
            progress=90,
            status="saving",
            message="保存生成结果..."
        )
        
        # 计算生成时间
        generation_time = time.time() - start_time
        
        # 保存图像结果
        poetry_image = self._save_image_result(
            db=db,
            task=task,
            image_url=result["image_url"],
            model_name=result.get("model", "unknown"),
            generation_time=generation_time
        )
        
        # 发送完成通知
        self._send_progress_update(
            task_id=self.request.id,
            user_id=str(task.user_id),
            progress=100,
            status="completed",
            message="图像生成完成！"
        )
        
        logger.info(f"Image generation completed: {poetry_image.id}")
        
        return {
            "status": "success",
            "image_id": str(poetry_image.id),
            "image_url": result["image_url"],
            "generation_time": generation_time
        }
        
    except Exception as e:
        logger.error(f"Image generation task failed: {e}")
        logger.error(traceback.format_exc())
        
        # 更新任务状态
        if 'task' in locals():
            task.status = TaskStatus.FAILED
            task.error_message = str(e)
            task.completed_at = db.execute(text("SELECT NOW()")).scalar()
            db.commit()
        
        raise
        
    finally:
        db.close()


@celery_app.task(bind=True, base=ImageGenerationTaskBase, name='regenerate_poetry_image')
def regenerate_poetry_image_task(self, task_id: str):
    """
    诗词意境图像再生成任务
    
    Args:
        task_id: 图像生成任务ID
    """
    db = next(get_db())
    start_time = time.time()
    
    try:
        logger.info(f"Starting image regeneration task: {task_id}")
        
        # 获取任务信息
        task = db.query(ImageGenerationTask).filter(
            ImageGenerationTask.id == task_id
        ).first()
        
        if not task:
            raise ValueError(f"Task not found: {task_id}")
        
        # 更新任务状态
        task.status = TaskStatus.PROCESSING
        task.started_at = db.execute(text("SELECT NOW()")).scalar()
        db.commit()
        
        # 发送开始通知
        self._send_progress_update(
            task_id=self.request.id,
            user_id=str(task.user_id),
            progress=10,
            status="starting",
            message="开始重新生成图像..."
        )
        
        # 获取父图像（如果是再生成）
        parent_image = None
        if hasattr(task, 'parent_image_id') and task.parent_image_id:
            parent_image = db.query(PoetryImage).filter(
                PoetryImage.id == task.parent_image_id
            ).first()
        
        # 获取诗词信息
        poetry = db.query(Poetry).filter(Poetry.id == task.poetry_id).first()
        if not poetry:
            raise ValueError(f"Poetry not found: {task.poetry_id}")
        
        # 获取用户API密钥
        api_key = self._get_active_image_generation_key(db, task.user_id)
        if not api_key:
            raise ValueError("未配置图像生成API密钥，请先在设置中配置")
        
        # 发送AI调用进度
        self._send_progress_update(
            task_id=self.request.id,
            user_id=str(task.user_id),
            progress=50,
            status="generating",
            message="调用AI服务重新生成图像..."
        )
        
        # 创建AI适配器
        adapter = self._create_ai_adapter(api_key)
        
        # 准备生成参数
        generation_params = _build_generation_params(task, api_key.provider)
        
        # 根据再生成模式调用不同的方法
        regeneration_mode = getattr(task, 'regeneration_mode', RegenerationMode.FULL)
        
        if regeneration_mode == RegenerationMode.REFINE and parent_image:
            # 微调模式 - 使用图像编辑功能（如果支持）
            try:
                result = adapter.edit_image(
                    image_url=parent_image.image_url,
                    prompt=task.adjustment_instruction or task.prompt,
                    **generation_params
                )
            except NotImplementedError:
                # 如果不支持编辑，降级到完全重新生成
                logger.warning(f"Provider {api_key.provider} doesn't support image editing, falling back to full regeneration")
                result = adapter.generate_image(
                    prompt=task.prompt,
                    **generation_params
                )
        
        elif regeneration_mode == RegenerationMode.INPAINT and parent_image:
            # 局部重绘模式
            mask_path = getattr(task, 'inpaint_mask_path', None)
            if mask_path:
                try:
                    result = adapter.edit_image(
                        image_url=parent_image.image_url,
                        prompt=task.adjustment_instruction or task.prompt,
                        mask_url=mask_path,  # 需要转换为URL
                        **generation_params
                    )
                except NotImplementedError:
                    # 如果不支持局部重绘，降级到完全重新生成
                    logger.warning(f"Provider {api_key.provider} doesn't support inpainting, falling back to full regeneration")
                    result = adapter.generate_image(
                        prompt=task.prompt,
                        **generation_params
                    )
            else:
                raise ValueError("局部重绘模式需要提供遮罩图像")
        
        else:
            # 完全重新生成模式
            result = adapter.generate_image(
                prompt=task.prompt,
                **generation_params
            )
        
        # 发送保存结果进度
        self._send_progress_update(
            task_id=self.request.id,
            user_id=str(task.user_id),
            progress=90,
            status="saving",
            message="保存生成结果..."
        )
        
        # 计算生成时间
        generation_time = time.time() - start_time
        
        # 保存图像结果
        poetry_image = self._save_image_result(
            db=db,
            task=task,
            image_url=result["image_url"],
            model_name=result.get("model", "unknown"),
            generation_time=generation_time,
            parent_image=parent_image
        )
        
        # 如果是再生成，设置相关字段
        if parent_image:
            poetry_image.adjustment_instruction = getattr(task, 'adjustment_instruction', None)
            poetry_image.regeneration_mode = regeneration_mode
            poetry_image.refinement_type = getattr(task, 'refinement_type', None)
            poetry_image.refinement_strength = getattr(task, 'refinement_strength', None)
            poetry_image.inpaint_mask_path = getattr(task, 'inpaint_mask_path', None)
            poetry_image.inpaint_coordinates = getattr(task, 'inpaint_coordinates', None)
            db.commit()
        
        # 发送完成通知
        self._send_progress_update(
            task_id=self.request.id,
            user_id=str(task.user_id),
            progress=100,
            status="completed",
            message="图像重新生成完成！"
        )
        
        logger.info(f"Image regeneration completed: {poetry_image.id}")
        
        return {
            "status": "success",
            "image_id": str(poetry_image.id),
            "image_url": result["image_url"],
            "generation_time": generation_time,
            "parent_image_id": str(parent_image.id) if parent_image else None
        }
        
    except Exception as e:
        logger.error(f"Image regeneration task failed: {e}")
        logger.error(traceback.format_exc())
        
        # 更新任务状态
        if 'task' in locals():
            task.status = TaskStatus.FAILED
            task.error_message = str(e)
            task.completed_at = db.execute(text("SELECT NOW()")).scalar()
            db.commit()
        
        raise
        
    finally:
        db.close()


def _get_provider_style(style: ImageStyle, provider: ServiceProvider) -> str:
    """
    根据服务商转换艺术风格参数
    
    Args:
        style: 统一的艺术风格枚举
        provider: 服务商
        
    Returns:
        服务商特定的风格参数
    """
    # 魔搭风格映射
    if provider == ServiceProvider.MODELSCOPE:
        style_map = {
            ImageStyle.INK_WASH: "<chinese ink painting>",
            ImageStyle.GONGBI: "<chinese gongbi painting>",
            ImageStyle.OIL_PAINTING: "<oil painting>",
            ImageStyle.MODERN_ILLUSTRATION: "<illustration>",
            ImageStyle.WATERCOLOR: "<watercolor>"
        }
        return style_map.get(style, "<auto>")
    
    # 智谱风格映射
    elif provider == ServiceProvider.ZHIPU:
        style_map = {
            ImageStyle.INK_WASH: "chinese_ink_painting",
            ImageStyle.GONGBI: "chinese_traditional",
            ImageStyle.OIL_PAINTING: "oil_painting",
            ImageStyle.MODERN_ILLUSTRATION: "illustration",
            ImageStyle.WATERCOLOR: "watercolor"
        }
        return style_map.get(style, "chinese_traditional")
    
    # OpenAI风格映射
    elif provider == ServiceProvider.OPENAI:
        style_map = {
            ImageStyle.INK_WASH: "natural",  # DALL-E 3只支持vivid和natural
            ImageStyle.GONGBI: "natural",
            ImageStyle.OIL_PAINTING: "vivid",
            ImageStyle.MODERN_ILLUSTRATION: "vivid",
            ImageStyle.WATERCOLOR: "natural"
        }
        return style_map.get(style, "natural")
    
    # 默认返回
    return "auto"


def _build_generation_params(task: ImageGenerationTask, provider: ServiceProvider) -> Dict[str, Any]:
    """
    构建图像生成参数
    
    Args:
        task: 图像生成任务
        provider: 服务商
        
    Returns:
        生成参数字典
    """
    import os
    
    params = {
        'size': task.size.value,
        'quality': task.quality.value,
        'style': _get_provider_style(task.style, provider)
    }
    
    # 如果是魔搭服务，添加模型ID和checkpoint参数
    if provider == ServiceProvider.MODELSCOPE:
        # 从环境变量读取模型ID
        model_id = os.getenv('MODELSCOPE_MODEL_ID', 'MusePublic/489_ckpt_FLUX_1')
        if model_id:
            params['model'] = model_id
            logger.info(f"Using ModelScope model: {model_id}")
        
        # 从环境变量读取checkpoint
        checkpoint = os.getenv('MODELSCOPE_CHECKPOINT', 'Qwen_Image_v1')
        if checkpoint:
            params['checkpoint'] = checkpoint
            logger.info(f"Using ModelScope checkpoint: {checkpoint}")
    
    return params