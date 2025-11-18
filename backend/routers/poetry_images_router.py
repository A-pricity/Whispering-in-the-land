"""
诗词意境图像生成API路由
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import desc, or_, and_
from typing import List, Optional
from uuid import UUID
import logging

from database import get_db
from auth import get_current_user
from models import User, PoetryImage, ImageGenerationTask
from schemas import (
    ImageGenerationRequest,
    ImageRegenerationRequest,
    ImageRefinementRequest,
    ImageInpaintRequest,
    ImageUpdateRequest,
    BatchDeleteRequest,
    ImageShareRequest,
    PoetryImageResponse,
    ImageTaskResponse,
    ImageListResponse,
    TaskCreationResponse,
    MessageResponse
)
from image_generation_service import ImageGenerationService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/poetry-images", tags=["poetry-images"])


@router.post("/generate", response_model=TaskCreationResponse)
async def generate_image(
    request: ImageGenerationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    生成诗词意境图像
    
    创建图像生成任务，返回任务ID用于跟踪进度
    """
    try:
        service = ImageGenerationService(db)
        
        # 转换枚举值
        from models import ImageGenerationType, ImageStyle, ImageSize, ImageQuality, ServiceProvider
        
        generation_type = ImageGenerationType(request.generation_type)
        style = ImageStyle(request.style)
        size = ImageSize(request.size)
        quality = ImageQuality(request.quality)
        
        # 转换 provider - 前端发送小写值，需要匹配枚举
        provider = None
        if request.provider:
            # 尝试直接匹配枚举值
            try:
                provider = ServiceProvider(request.provider.lower())
            except ValueError:
                # 如果失败，尝试通过枚举名匹配
                try:
                    provider = ServiceProvider[request.provider.upper()]
                except KeyError:
                    raise ValueError(f"不支持的服务提供商: {request.provider}")
        
        task = await service.create_generation_task(
            user_id=current_user.id,
            poetry_id=request.poetry_id,
            generation_type=generation_type,
            user_description=request.user_description,
            knowledge_points=request.knowledge_points,
            style=style,
            size=size,
            quality=quality,
            provider=provider
        )
        
        return TaskCreationResponse(
            task_id=task.id,
            status=task.status.value,
            message="图像生成任务已创建"
        )
        
    except ValueError as e:
        logger.error(f"Image generation validation error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Image generation error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"图像生成任务创建失败: {str(e)}"
        )


@router.get("", response_model=ImageListResponse)
def get_images(
    poetry_id: Optional[UUID] = Query(None, description="诗词ID筛选"),
    generation_type: Optional[str] = Query(None, description="生成类型筛选"),
    style: Optional[str] = Query(None, description="艺术风格筛选"),
    is_shared: Optional[bool] = Query(None, description="是否分享筛选"),
    include_public: bool = Query(False, description="是否包含公开图像"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取图像列表
    
    默认返回当前用户的图像。
    如果设置 include_public=true，则返回：
    - 当前用户的所有图像
    - 其他用户的公开图像（is_public=true 或 is_shared_to_class=true）
    
    支持按诗词、生成类型、风格等条件筛选，支持分页
    """
    try:
        service = ImageGenerationService(db)
        
        # 构建筛选条件
        filters = {}
        if poetry_id:
            filters['poetry_id'] = poetry_id
        if generation_type:
            filters['generation_type'] = generation_type
        if style:
            filters['style'] = style
        if is_shared is not None:
            filters['is_shared_to_class'] = is_shared
        
        # 如果包含公开图像，使用不同的查询方法
        if include_public:
            from sqlalchemy import or_, and_, desc, func
            
            # 构建查询：当前用户的图像 OR 公开的图像
            query = db.query(PoetryImage).filter(
                or_(
                    PoetryImage.user_id == current_user.id,
                    PoetryImage.is_public == True,
                    PoetryImage.is_shared_to_class == True
                )
            )
            
            # 应用筛选条件
            if poetry_id:
                query = query.filter(PoetryImage.poetry_id == poetry_id)
            if generation_type:
                query = query.filter(PoetryImage.generation_type == generation_type)
            if style:
                query = query.filter(PoetryImage.style == style)
            if is_shared is not None:
                query = query.filter(PoetryImage.is_shared_to_class == is_shared)
            
            # 获取总数
            total = query.count()
            
            # 分页查询
            offset = (page - 1) * page_size
            images = query.order_by(desc(PoetryImage.created_at)).offset(offset).limit(page_size).all()
        else:
            # 只查询当前用户的图像
            images, total = service.get_user_images(
                user_id=current_user.id,
                filters=filters,
                page=page,
                page_size=page_size
            )
        
        # 转换为响应模型
        image_responses = []
        for image in images:
            try:
                # 使用 model_validate 代替 from_orm (Pydantic v2)
                # Pydantic v2 会自动处理枚举值的转换
                image_response = PoetryImageResponse.model_validate(image, from_attributes=True)
                # 加载关联的诗词信息
                if image.poetry:
                    from schemas import PoetryResponse
                    image_response.poetry = PoetryResponse.model_validate(image.poetry, from_attributes=True)
                image_responses.append(image_response)
            except Exception as e:
                logger.error(f"Failed to convert image {image.id}: {e}", exc_info=True)
                continue
        
        return ImageListResponse(
            images=image_responses,
            total=total,
            page=page,
            page_size=page_size
        )
        
    except Exception as e:
        logger.error(f"Get images error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取图像列表失败: {str(e)}"
        )


@router.get("/{image_id}", response_model=PoetryImageResponse)
def get_image(
    image_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取图像详情
    
    返回图像的完整信息，包括生成参数、版本信息等
    """
    try:
        service = ImageGenerationService(db)
        image = service.get_image_by_id(image_id, current_user.id)
        
        if not image:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="图像不存在或无访问权限"
            )
        
        # 增加浏览次数
        image.view_count += 1
        db.commit()
        
        # 转换为响应模型
        image_response = PoetryImageResponse.model_validate(image, from_attributes=True)
        if image.poetry:
            from schemas import PoetryResponse
            image_response.poetry = PoetryResponse.model_validate(image.poetry, from_attributes=True)
        
        return image_response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get image error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取图像详情失败"
        )


@router.patch("/{image_id}", response_model=PoetryImageResponse)
def update_image(
    image_id: UUID,
    request: ImageUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    更新图像元数据
    
    允许更新创作说明、知识点标签、分享状态等信息
    """
    try:
        service = ImageGenerationService(db)
        
        # 过滤掉None值
        update_data = {k: v for k, v in request.model_dump().items() if v is not None}
        
        image = service.update_image(
            image_id=image_id,
            user_id=current_user.id,
            update_data=update_data
        )
        
        # 转换为响应模型
        image_response = PoetryImageResponse.model_validate(image, from_attributes=True)
        if image.poetry:
            from schemas import PoetryResponse
            image_response.poetry = PoetryResponse.model_validate(image.poetry, from_attributes=True)
        
        return image_response
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Update image error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新图像失败"
        )


@router.delete("/{image_id}", response_model=MessageResponse)
def delete_image(
    image_id: UUID,
    delete_versions: bool = Query(False, description="是否同时删除所有子版本"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    删除图像
    
    可选择是否同时删除所有子版本
    """
    try:
        service = ImageGenerationService(db)
        
        deleted_count = service.delete_image(
            image_id=image_id,
            user_id=current_user.id,
            delete_versions=delete_versions
        )
        
        return MessageResponse(
            message=f"成功删除 {deleted_count} 个图像"
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Delete image error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="删除图像失败"
        )


@router.post("/batch-delete", response_model=MessageResponse)
def batch_delete_images(
    request: BatchDeleteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    批量删除图像
    
    删除多个图像，返回成功删除的数量和失败的ID列表
    """
    try:
        service = ImageGenerationService(db)
        
        deleted_count, failed_ids = service.batch_delete_images(
            image_ids=request.image_ids,
            user_id=current_user.id,
            delete_versions=request.delete_versions
        )
        
        message = f"成功删除 {deleted_count} 个图像"
        if failed_ids:
            message += f"，{len(failed_ids)} 个图像删除失败"
        
        return MessageResponse(message=message)
        
    except Exception as e:
        logger.error(f"Batch delete images error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="批量删除图像失败"
        )


@router.get("/{image_id}/versions", response_model=List[PoetryImageResponse])
def get_image_versions(
    image_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取图像的所有版本
    
    返回指定图像的完整版本历史
    """
    try:
        service = ImageGenerationService(db)
        versions = service.get_image_versions(image_id, current_user.id)
        
        # 转换为响应模型
        version_responses = []
        for version in versions:
            version_response = PoetryImageResponse.model_validate(version, from_attributes=True)
            if version.poetry:
                from schemas import PoetryResponse
                version_response.poetry = PoetryResponse.model_validate(version.poetry, from_attributes=True)
            version_responses.append(version_response)
        
        return version_responses
        
    except Exception as e:
        logger.error(f"Get image versions error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取图像版本失败"
        )


@router.post("/{image_id}/share", response_model=MessageResponse)
def share_image(
    image_id: UUID,
    request: ImageShareRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    分享图像到班级
    
    只有教师可以将图像分享到自己的班级
    """
    try:
        service = ImageGenerationService(db)
        
        image = service.share_image_to_class(
            image_id=image_id,
            user_id=current_user.id,
            class_id=request.class_id,
            description=request.description
        )
        
        return MessageResponse(
            message="图像已成功分享到班级"
        )
        
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Share image error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="分享图像失败"
        )

@router.post("/{image_id}/regenerate", response_model=TaskCreationResponse)
async def regenerate_image(
    image_id: UUID,
    request: ImageRegenerationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    重新生成图像
    
    基于现有图像和调整指令重新生成新版本
    """
    try:
        service = ImageGenerationService(db)
        
        # 转换枚举值
        from models import RegenerationMode, ImageStyle, ImageSize, ImageQuality, ServiceProvider
        
        regeneration_mode = RegenerationMode(request.regeneration_mode)
        new_style = ImageStyle(request.style) if request.style else None
        new_size = ImageSize(request.size) if request.size else None
        new_quality = ImageQuality(request.quality) if request.quality else None
        provider = ServiceProvider(request.provider) if request.provider else None
        
        task = await service.regenerate_image(
            user_id=current_user.id,
            parent_image_id=image_id,
            adjustment_instruction=request.adjustment_instruction,
            regeneration_mode=regeneration_mode,
            new_style=new_style,
            new_size=new_size,
            new_quality=new_quality,
            provider=provider
        )
        
        return TaskCreationResponse(
            task_id=task.id,
            status=task.status.value,
            message="图像再生成任务已创建"
        )
        
    except ValueError as e:
        logger.error(f"Image regeneration validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Image regeneration error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="图像再生成任务创建失败"
        )


@router.post("/{image_id}/refine", response_model=TaskCreationResponse)
async def refine_image(
    image_id: UUID,
    request: ImageRefinementRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    微调图像
    
    对图像进行细微调整，保持整体风格不变
    """
    try:
        service = ImageGenerationService(db)
        
        # 转换枚举值
        from models import RefinementType
        
        refinement_type = RefinementType(request.refinement_type)
        
        task = await service.refine_image(
            user_id=current_user.id,
            parent_image_id=image_id,
            refinement_type=refinement_type,
            refinement_instruction=request.refinement_instruction,
            strength=request.strength
        )
        
        return TaskCreationResponse(
            task_id=task.id,
            status=task.status.value,
            message="图像微调任务已创建"
        )
        
    except ValueError as e:
        logger.error(f"Image refinement validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Image refinement error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="图像微调任务创建失败"
        )


@router.post("/{image_id}/inpaint", response_model=TaskCreationResponse)
async def inpaint_image(
    image_id: UUID,
    request: ImageInpaintRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    局部重绘图像
    
    对图像的特定区域进行重绘，需要提供遮罩数据
    """
    try:
        service = ImageGenerationService(db)
        
        task = await service.inpaint_image(
            user_id=current_user.id,
            parent_image_id=image_id,
            mask_data=request.mask_data,
            inpaint_instruction=request.inpaint_instruction,
            mask_coordinates=request.mask_coordinates
        )
        
        return TaskCreationResponse(
            task_id=task.id,
            status=task.status.value,
            message="局部重绘任务已创建"
        )
        
    except ValueError as e:
        logger.error(f"Image inpaint validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Image inpaint error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="局部重绘任务创建失败"
        )


@router.get("/tasks/list", response_model=List[ImageTaskResponse])
def get_user_tasks(
    status: Optional[str] = Query(None, description="任务状态筛选"),
    limit: int = Query(50, ge=1, le=100, description="返回数量限制"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取用户的任务列表
    
    返回用户的图像生成任务，支持按状态筛选
    """
    try:
        from models import TaskStatus
        
        from sqlalchemy.orm import joinedload
        
        # 构建查询，预加载诗词信息
        query = db.query(ImageGenerationTask).filter(
            ImageGenerationTask.user_id == current_user.id
        ).options(
            joinedload(ImageGenerationTask.poetry)
        )
        
        # 状态筛选
        if status:
            try:
                task_status = TaskStatus(status)
                query = query.filter(ImageGenerationTask.status == task_status)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"无效的任务状态: {status}"
                )
        
        # 按创建时间倒序，限制数量
        tasks = query.order_by(desc(ImageGenerationTask.created_at)).limit(limit).all()
        
        # 转换为响应模型
        task_responses = []
        for task in tasks:
            # 计算进度
            progress = None
            if task.status.value == "pending":
                progress = 0
            elif task.status.value == "processing":
                progress = 50
            elif task.status.value == "completed":
                progress = 100
            elif task.status.value == "failed":
                progress = 0
            
            task_responses.append(ImageTaskResponse(
                task_id=task.id,
                poetry_id=task.poetry_id,
                status=task.status.value,
                progress=progress,
                result_image_id=task.result_image_id,
                error_message=task.error_message,
                created_at=task.created_at,
                started_at=task.started_at,
                completed_at=task.completed_at,
                poetry_title=task.poetry.title if task.poetry else None
            ))
        
        return task_responses
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get user tasks error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取任务列表失败: {str(e)}"
        )


@router.get("/tasks/{task_id}", response_model=ImageTaskResponse)
def get_task_status(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    查询图像生成任务状态
    
    返回任务的当前状态、进度和结果信息
    """
    try:
        from sqlalchemy.orm import joinedload
        
        # 查询任务记录，预加载诗词信息
        task = db.query(ImageGenerationTask).filter(
            ImageGenerationTask.id == task_id,
            ImageGenerationTask.user_id == current_user.id
        ).options(
            joinedload(ImageGenerationTask.poetry)
        ).first()
        
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="任务不存在或无访问权限"
            )
        
        # 计算进度百分比
        progress = None
        if task.status.value == "pending":
            progress = 0
        elif task.status.value == "processing":
            progress = 50  # 处理中默认50%
        elif task.status.value == "completed":
            progress = 100
        elif task.status.value == "failed":
            progress = 0
        
        return ImageTaskResponse(
            task_id=task.id,
            poetry_id=task.poetry_id,
            status=task.status.value,
            progress=progress,
            result_image_id=task.result_image_id,
            error_message=task.error_message,
            created_at=task.created_at,
            started_at=task.started_at,
            completed_at=task.completed_at,
            poetry_title=task.poetry.title if task.poetry else None
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get task status error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="查询任务状态失败"
        )