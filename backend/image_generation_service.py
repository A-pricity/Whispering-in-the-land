"""
图像生成核心服务
负责协调整个图像生成流程，包括任务创建、再生成、微调和局部重绘
"""
from typing import Dict, Any, Optional, List, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc
from uuid import UUID, uuid4
import logging
from datetime import datetime

from models import (
    PoetryImage, ImageGenerationTask, Poetry, User, Class, APIKey,
    ImageGenerationType, ImageStyle, ImageSize, ImageQuality,
    RegenerationMode, RefinementType, TaskStatus, ServiceProvider,
    FunctionType
)
from intelligent_prompt_builder import IntelligentPromptBuilder
from ai_adapters import AIServiceFactory, AIServiceException
from encryption_service import EncryptionService
from tasks import celery_app
from image_cache_service import image_cache_service
from image_query_optimizer import ImageQueryOptimizer

logger = logging.getLogger(__name__)


class ImageGenerationService:
    """图像生成服务"""
    
    def __init__(self, db: Session):
        self.db = db
        self.prompt_builder = IntelligentPromptBuilder(db)
        self.encryption_service = EncryptionService()
        self.query_optimizer = ImageQueryOptimizer(db)
    
    async def create_generation_task(
        self,
        user_id: UUID,
        poetry_id: UUID,
        generation_type: ImageGenerationType,
        user_description: Optional[str] = None,
        knowledge_points: Optional[List[str]] = None,
        style: ImageStyle = ImageStyle.INK_WASH,
        size: ImageSize = ImageSize.SQUARE,
        quality: ImageQuality = ImageQuality.STANDARD,
        provider: Optional[ServiceProvider] = None
    ) -> ImageGenerationTask:
        """
        创建图像生成任务
        
        Args:
            user_id: 用户ID
            poetry_id: 诗词ID
            generation_type: 生成类型
            user_description: 用户描述
            knowledge_points: 知识点列表
            style: 艺术风格
            size: 图像尺寸
            quality: 图像质量
            provider: AI服务提供商（可选，自动选择）
            
        Returns:
            任务对象
        """
        # 验证诗词存在
        poetry = self.db.query(Poetry).filter(Poetry.id == poetry_id).first()
        if not poetry:
            raise ValueError(f"Poetry with id {poetry_id} not found")
        
        # 验证用户存在
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError(f"User with id {user_id} not found")
        
        # 获取或选择AI服务提供商
        if not provider:
            provider = self._get_user_preferred_image_provider(user_id)
        
        # 验证用户是否配置了对应的API密钥
        api_key = self._get_active_image_generation_key(user_id, provider)
        if not api_key:
            raise ValueError(f"No active {provider.value} API key found for image generation")
        
        # 尝试从缓存获取提示词
        cached_prompt = image_cache_service.get_cached_prompt(
            str(poetry_id),
            generation_type,
            style,
            user_description,
            knowledge_points
        )
        
        if cached_prompt:
            logger.info(f"Using cached prompt for poetry {poetry_id}")
            prompt_result = cached_prompt
        else:
            # 构建提示词
            prompt_result = self.prompt_builder.build_prompt(
                poetry=poetry,
                generation_type=generation_type,
                user_description=user_description,
                knowledge_points=knowledge_points,
                style=style,
                user_id=str(user_id)
            )
            
            # 缓存提示词结果
            image_cache_service.cache_prompt_result(
                str(poetry_id),
                generation_type,
                style,
                prompt_result,
                user_description,
                knowledge_points
            )
        
        # 先创建任务记录
        task = ImageGenerationTask(
            id=uuid4(),
            user_id=user_id,
            poetry_id=poetry_id,
            celery_task_id=None,  # 稍后更新
            status=TaskStatus.PENDING,
            generation_type=generation_type,
            prompt=prompt_result["prompt"],
            user_description=user_description,
            style=style,
            size=size,
            quality=quality,
            knowledge_points=knowledge_points,
            provider=provider
        )
        
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        
        # 创建Celery任务，只传递task_id
        from image_generation_tasks import generate_poetry_image_task
        celery_task = generate_poetry_image_task.delay(str(task.id))
        
        # 更新任务记录的celery_task_id
        task.celery_task_id = celery_task.id
        self.db.commit()
        self.db.refresh(task)
        
        # 缓存任务状态
        image_cache_service.cache_task_status(
            str(task.id),
            status=TaskStatus.PENDING.value,
            progress=0
        )
        
        logger.info(f"Created image generation task {task.id} for user {user_id}")
        return task
    
    async def regenerate_image(
        self,
        user_id: UUID,
        parent_image_id: UUID,
        adjustment_instruction: str,
        regeneration_mode: RegenerationMode = RegenerationMode.FULL,
        new_style: Optional[ImageStyle] = None,
        new_size: Optional[ImageSize] = None,
        new_quality: Optional[ImageQuality] = None,
        provider: Optional[ServiceProvider] = None
    ) -> ImageGenerationTask:
        """
        重新生成图像
        
        Args:
            user_id: 用户ID
            parent_image_id: 父图像ID
            adjustment_instruction: 调整指令
            regeneration_mode: 再生成模式
            new_style: 新的艺术风格（可选）
            new_size: 新的图像尺寸（可选）
            new_quality: 新的图像质量（可选）
            provider: AI服务提供商（可选）
            
        Returns:
            任务对象
        """
        # 验证父图像存在且属于用户
        parent_image = self.db.query(PoetryImage).filter(
            and_(
                PoetryImage.id == parent_image_id,
                PoetryImage.user_id == user_id
            )
        ).first()
        
        if not parent_image:
            raise ValueError(f"Parent image {parent_image_id} not found or access denied")
        
        # 使用父图像的参数作为默认值
        style = new_style or parent_image.style
        size = new_size or parent_image.size
        quality = new_quality or parent_image.quality
        provider = provider or parent_image.provider
        
        # 构建新的提示词（基于原提示词和调整指令）
        new_prompt = self._build_regeneration_prompt(
            original_prompt=parent_image.prompt,
            adjustment_instruction=adjustment_instruction,
            regeneration_mode=regeneration_mode
        )
        
        # 验证API密钥
        api_key = self._get_active_image_generation_key(user_id, provider)
        if not api_key:
            raise ValueError(f"No active {provider.value} API key found for image generation")
        
        # 先创建任务记录
        task = ImageGenerationTask(
            id=uuid4(),
            user_id=user_id,
            poetry_id=parent_image.poetry_id,
            celery_task_id=None,  # 稍后更新
            status=TaskStatus.PENDING,
            generation_type=parent_image.generation_type,
            prompt=new_prompt,
            user_description=parent_image.user_description,
            style=style,
            size=size,
            quality=quality,
            knowledge_points=parent_image.knowledge_points,
            provider=provider
        )
        
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        
        # 创建Celery任务，只传递task_id
        from image_generation_tasks import regenerate_poetry_image_task
        celery_task = regenerate_poetry_image_task.delay(str(task.id))
        
        # 更新任务记录的celery_task_id
        task.celery_task_id = celery_task.id
        self.db.commit()
        self.db.refresh(task)
        
        logger.info(f"Created regeneration task {task.id} for image {parent_image_id}")
        return task
    
    async def refine_image(
        self,
        user_id: UUID,
        parent_image_id: UUID,
        refinement_type: RefinementType,
        refinement_instruction: str,
        strength: float = 0.7
    ) -> ImageGenerationTask:
        """
        微调图像
        
        保持原图整体风格，只进行细微调整
        
        Args:
            user_id: 用户ID
            parent_image_id: 父图像ID
            refinement_type: 微调类型
            refinement_instruction: 微调指令
            strength: 微调强度 (0-1)
            
        Returns:
            任务对象
        """
        # 验证强度范围
        if not 0 <= strength <= 1:
            raise ValueError("Refinement strength must be between 0 and 1")
        
        # 验证父图像存在且属于用户
        parent_image = self.db.query(PoetryImage).filter(
            and_(
                PoetryImage.id == parent_image_id,
                PoetryImage.user_id == user_id
            )
        ).first()
        
        if not parent_image:
            raise ValueError(f"Parent image {parent_image_id} not found or access denied")
        
        # 构建微调提示词
        refined_prompt = self._build_refinement_prompt(
            original_prompt=parent_image.prompt,
            refinement_type=refinement_type,
            refinement_instruction=refinement_instruction,
            strength=strength
        )
        
        # 验证API密钥
        api_key = self._get_active_image_generation_key(user_id, parent_image.provider)
        if not api_key:
            raise ValueError(f"No active {parent_image.provider.value} API key found")
        
        # 先创建任务记录
        task = ImageGenerationTask(
            id=uuid4(),
            user_id=user_id,
            poetry_id=parent_image.poetry_id,
            celery_task_id=None,  # 稍后更新
            status=TaskStatus.PENDING,
            generation_type=parent_image.generation_type,
            prompt=refined_prompt,
            user_description=parent_image.user_description,
            style=parent_image.style,
            size=parent_image.size,
            quality=parent_image.quality,
            knowledge_points=parent_image.knowledge_points,
            provider=parent_image.provider
        )
        
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        
        # 创建Celery任务，只传递task_id
        from image_generation_tasks import refine_poetry_image_task
        celery_task = refine_poetry_image_task.delay(str(task.id))
        
        # 更新任务记录的celery_task_id
        task.celery_task_id = celery_task.id
        self.db.commit()
        self.db.refresh(task)
        
        logger.info(f"Created refinement task {task.id} for image {parent_image_id}")
        return task
    
    async def inpaint_image(
        self,
        user_id: UUID,
        parent_image_id: UUID,
        mask_data: str,
        inpaint_instruction: str,
        mask_coordinates: Optional[Dict] = None
    ) -> ImageGenerationTask:
        """
        局部重绘图像
        
        Args:
            user_id: 用户ID
            parent_image_id: 父图像ID
            mask_data: 遮罩图像数据（base64）
            inpaint_instruction: 重绘指令
            mask_coordinates: 遮罩区域坐标
            
        Returns:
            任务对象
        """
        # 验证父图像存在且属于用户
        parent_image = self.db.query(PoetryImage).filter(
            and_(
                PoetryImage.id == parent_image_id,
                PoetryImage.user_id == user_id
            )
        ).first()
        
        if not parent_image:
            raise ValueError(f"Parent image {parent_image_id} not found or access denied")
        
        # 检查服务商是否支持局部重绘（目前只有OpenAI支持）
        if parent_image.provider != ServiceProvider.OPENAI:
            raise ValueError(f"Provider {parent_image.provider.value} does not support inpainting")
        
        # 验证API密钥
        api_key = self._get_active_image_generation_key(user_id, parent_image.provider)
        if not api_key:
            raise ValueError(f"No active {parent_image.provider.value} API key found")
        
        # 构建局部重绘提示词
        inpaint_prompt = self._build_inpaint_prompt(
            original_prompt=parent_image.prompt,
            inpaint_instruction=inpaint_instruction
        )
        
        # 先创建任务记录
        task = ImageGenerationTask(
            id=uuid4(),
            user_id=user_id,
            poetry_id=parent_image.poetry_id,
            celery_task_id=None,  # 稍后更新
            status=TaskStatus.PENDING,
            generation_type=parent_image.generation_type,
            prompt=inpaint_prompt,
            user_description=parent_image.user_description,
            style=parent_image.style,
            size=parent_image.size,
            quality=parent_image.quality,
            knowledge_points=parent_image.knowledge_points,
            provider=parent_image.provider
        )
        
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        
        # 创建Celery任务，只传递task_id
        from image_generation_tasks import inpaint_poetry_image_task
        celery_task = inpaint_poetry_image_task.delay(str(task.id))
        
        # 更新任务记录的celery_task_id
        task.celery_task_id = celery_task.id
        self.db.commit()
        self.db.refresh(task)
        
        logger.info(f"Created inpaint task {task.id} for image {parent_image_id}")
        return task
    
    def get_user_images(
        self,
        user_id: UUID,
        filters: Optional[Dict] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Tuple[List[PoetryImage], int]:
        """
        获取用户的图像列表
        
        Args:
            user_id: 用户ID
            filters: 筛选条件（poetry_id, generation_type, style等）
            page: 页码
            page_size: 每页数量
            
        Returns:
            (图像列表, 总数)
        """
        # 使用查询优化器
        return self.query_optimizer.get_user_images_optimized(
            user_id, filters, page, page_size
        )
    
    def get_image_by_id(
        self,
        image_id: UUID,
        user_id: Optional[UUID] = None
    ) -> Optional[PoetryImage]:
        """
        获取图像详情
        
        Args:
            image_id: 图像ID
            user_id: 用户ID（用于权限检查）
            
        Returns:
            图像对象，如果不存在或无权限则返回None
        """
        # 尝试从缓存获取图像URL（如果需要的话）
        cached_url = image_cache_service.get_cached_image_url(str(image_id))
        
        query = self.db.query(PoetryImage).filter(PoetryImage.id == image_id)
        
        # 如果提供了用户ID，检查权限
        if user_id:
            # 用户可以查看自己的图像或公开分享的图像
            query = query.filter(
                or_(
                    PoetryImage.user_id == user_id,
                    PoetryImage.is_public == True,
                    PoetryImage.is_shared_to_class == True
                )
            )
        
        image = query.first()
        
        # 如果找到图像且有缓存的URL，可以使用缓存的URL
        if image and cached_url and not image.image_url:
            image.image_url = cached_url
        
        return image
    
    def update_image(
        self,
        image_id: UUID,
        user_id: UUID,
        update_data: Dict[str, Any]
    ) -> PoetryImage:
        """
        更新图像元数据
        
        Args:
            image_id: 图像ID
            user_id: 用户ID（用于权限检查）
            update_data: 更新数据
            
        Returns:
            更新后的图像对象
            
        Raises:
            PermissionError: 无权限更新
            ValueError: 图像不存在
        """
        # 验证图像存在且属于用户
        image = self.db.query(PoetryImage).filter(
            and_(
                PoetryImage.id == image_id,
                PoetryImage.user_id == user_id
            )
        ).first()
        
        if not image:
            raise ValueError(f"Image {image_id} not found or access denied")
        
        # 允许更新的字段
        allowed_fields = {
            'user_description', 'knowledge_points', 'is_shared_to_class',
            'class_id', 'is_public'
        }
        
        # 更新字段
        for field, value in update_data.items():
            if field in allowed_fields and hasattr(image, field):
                setattr(image, field, value)
        
        image.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(image)
        
        # 使相关缓存失效
        image_cache_service.invalidate_user_image_list(str(user_id))
        
        logger.info(f"Updated image {image_id} metadata")
        return image
    
    def delete_image(
        self,
        image_id: UUID,
        user_id: UUID,
        delete_versions: bool = False
    ) -> int:
        """
        删除图像
        
        Args:
            image_id: 图像ID
            user_id: 用户ID（用于权限检查）
            delete_versions: 是否同时删除所有子版本
            
        Returns:
            删除的图像数量
            
        Raises:
            PermissionError: 无权限删除
            ValueError: 图像不存在
        """
        # 验证图像存在且属于用户
        image = self.db.query(PoetryImage).filter(
            and_(
                PoetryImage.id == image_id,
                PoetryImage.user_id == user_id
            )
        ).first()
        
        if not image:
            raise ValueError(f"Image {image_id} not found or access denied")
        
        deleted_count = 0
        
        if delete_versions:
            # 删除所有版本（包括子版本）
            # 找到根图像
            root_image = image
            while root_image.parent_image_id:
                root_image = self.db.query(PoetryImage).filter(
                    PoetryImage.id == root_image.parent_image_id
                ).first()
            
            # 递归删除所有版本
            deleted_count = self._delete_image_tree(root_image)
        else:
            # 只删除指定图像
            self.db.delete(image)
            deleted_count = 1
        
        self.db.commit()
        
        # 使相关缓存失效
        image_cache_service.invalidate_user_image_list(str(user_id))
        image_cache_service.invalidate_image_url(str(image_id))
        
        logger.info(f"Deleted {deleted_count} images starting from {image_id}")
        return deleted_count
    
    def batch_delete_images(
        self,
        image_ids: List[UUID],
        user_id: UUID,
        delete_versions: bool = False
    ) -> Tuple[int, List[UUID]]:
        """
        批量删除图像
        
        Args:
            image_ids: 图像ID列表
            user_id: 用户ID（用于权限检查）
            delete_versions: 是否同时删除所有子版本
            
        Returns:
            (成功删除数量, 失败的ID列表)
        """
        deleted_count = 0
        failed_ids = []
        
        for image_id in image_ids:
            try:
                count = self.delete_image(image_id, user_id, delete_versions)
                deleted_count += count
            except (ValueError, PermissionError) as e:
                logger.warning(f"Failed to delete image {image_id}: {e}")
                failed_ids.append(image_id)
        
        return deleted_count, failed_ids
    
    def get_image_versions(
        self,
        image_id: UUID,
        user_id: Optional[UUID] = None
    ) -> List[PoetryImage]:
        """
        获取图像的所有版本
        
        Args:
            image_id: 图像ID（可以是任意版本）
            user_id: 用户ID（用于权限检查）
            
        Returns:
            版本列表（按版本号排序）
        """
        # 先获取指定图像
        image = self.get_image_by_id(image_id, user_id)
        if not image:
            return []
        
        # 使用查询优化器
        return self.query_optimizer.get_image_versions_optimized(image_id, user_id)
    
    def share_image_to_class(
        self,
        image_id: UUID,
        user_id: UUID,
        class_id: UUID,
        description: Optional[str] = None
    ) -> PoetryImage:
        """
        分享图像到班级
        
        Args:
            image_id: 图像ID
            user_id: 用户ID（必须是教师）
            class_id: 班级ID
            description: 分享说明
            
        Returns:
            更新后的图像对象
            
        Raises:
            PermissionError: 无权限分享（非教师或非班级教师）
        """
        # 验证用户是教师
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user or user.role.value != 'teacher':
            raise PermissionError("Only teachers can share images to class")
        
        # 验证班级存在且用户是该班级的教师
        class_obj = self.db.query(Class).filter(
            and_(
                Class.id == class_id,
                Class.teacher_id == user_id
            )
        ).first()
        
        if not class_obj:
            raise PermissionError("Class not found or you are not the teacher of this class")
        
        # 验证图像存在且属于用户
        image = self.db.query(PoetryImage).filter(
            and_(
                PoetryImage.id == image_id,
                PoetryImage.user_id == user_id
            )
        ).first()
        
        if not image:
            raise ValueError(f"Image {image_id} not found or access denied")
        
        # 更新分享状态
        image.is_shared_to_class = True
        image.class_id = class_id
        if description:
            image.user_description = description
        image.updated_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(image)
        
        logger.info(f"Shared image {image_id} to class {class_id}")
        return image
    
    def get_user_generation_stats(
        self,
        user_id: UUID,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        获取用户图像生成统计
        
        Args:
            user_id: 用户ID
            days: 统计天数
            
        Returns:
            统计数据
        """
        return self.query_optimizer.get_user_generation_stats_optimized(user_id, days)
    
    def get_user_tasks(
        self,
        user_id: UUID,
        status_filter: Optional[List[TaskStatus]] = None,
        limit: int = 50
    ) -> List[ImageGenerationTask]:
        """
        获取用户任务列表
        
        Args:
            user_id: 用户ID
            status_filter: 状态过滤
            limit: 返回数量限制
            
        Returns:
            任务列表
        """
        return self.query_optimizer.get_user_tasks_optimized(user_id, status_filter, limit)
    
    def _get_user_preferred_image_provider(self, user_id: UUID) -> ServiceProvider:
        """获取用户首选的图像生成服务提供商"""
        # 查找用户激活的图像生成API密钥
        api_key = self.db.query(APIKey).filter(
            and_(
                APIKey.user_id == user_id,
                APIKey.function_type == FunctionType.IMAGE_GENERATION,
                APIKey.is_active == True
            )
        ).first()
        
        if api_key:
            return api_key.provider
        
        # 默认使用魔搭
        return ServiceProvider.MODELSCOPE
    
    def _get_active_image_generation_key(
        self,
        user_id: UUID,
        provider: ServiceProvider
    ) -> Optional[APIKey]:
        """获取用户激活的图像生成API密钥"""
        return self.db.query(APIKey).filter(
            and_(
                APIKey.user_id == user_id,
                APIKey.provider == provider,
                APIKey.function_type == FunctionType.IMAGE_GENERATION,
                APIKey.is_active == True
            )
        ).first()
    
    def _build_regeneration_prompt(
        self,
        original_prompt: str,
        adjustment_instruction: str,
        regeneration_mode: RegenerationMode
    ) -> str:
        """构建再生成提示词"""
        if regeneration_mode == RegenerationMode.FULL:
            # 完全重新生成：将调整指令融入原提示词
            return f"{original_prompt}\n\n特别调整要求：{adjustment_instruction}"
        else:
            # 其他模式暂时使用相同逻辑
            return f"{original_prompt}\n\n调整指令：{adjustment_instruction}"
    
    def _build_refinement_prompt(
        self,
        original_prompt: str,
        refinement_type: RefinementType,
        refinement_instruction: str,
        strength: float
    ) -> str:
        """构建微调提示词"""
        refinement_type_map = {
            RefinementType.ADJUST_COLOR: "色彩调整",
            RefinementType.ADJUST_COMPOSITION: "构图调整",
            RefinementType.ADJUST_DETAIL: "细节调整",
            RefinementType.ADJUST_LIGHTING: "光影调整",
            RefinementType.ADJUST_ATMOSPHERE: "氛围调整"
        }
        
        type_desc = refinement_type_map.get(refinement_type, "微调")
        strength_desc = "轻微" if strength < 0.3 else "适中" if strength < 0.7 else "明显"
        
        return f"{original_prompt}\n\n{type_desc}（{strength_desc}强度）：{refinement_instruction}"
    
    def _build_inpaint_prompt(
        self,
        original_prompt: str,
        inpaint_instruction: str
    ) -> str:
        """构建局部重绘提示词"""
        return f"基于原图进行局部重绘：{inpaint_instruction}\n\n原图描述：{original_prompt}"
    
    def _delete_image_tree(self, image: PoetryImage) -> int:
        """递归删除图像及其所有子版本"""
        count = 0
        
        # 先删除所有子版本
        child_images = self.db.query(PoetryImage).filter(
            PoetryImage.parent_image_id == image.id
        ).all()
        
        for child in child_images:
            count += self._delete_image_tree(child)
        
        # 删除当前图像
        self.db.delete(image)
        count += 1
        
        return count
    
    def _collect_image_versions(self, image: PoetryImage, versions: List[PoetryImage]):
        """递归收集图像的所有版本"""
        versions.append(image)
        
        # 收集子版本
        child_images = self.db.query(PoetryImage).filter(
            PoetryImage.parent_image_id == image.id
        ).all()
        
        for child in child_images:
            self._collect_image_versions(child, versions)