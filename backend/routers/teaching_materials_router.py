"""
教学材料管理API路由
提供教学材料的生成、查询、删除等功能
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List, Optional
from uuid import UUID
import logging

from database import get_db
from models import User, TeachingMaterial, Poetry, AITask, TaskStatus
from auth import get_current_user
from rbac_utils import require_role
from schemas import MessageResponse
from teaching_material_tasks import (
    generate_teaching_material,
    generate_multiple_materials,
    MaterialType
)
from pydantic import BaseModel, Field
from rate_limits import limiter, RateLimits
from fastapi import Request as FastAPIRequest
from datetime import datetime

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/teaching-materials", tags=["teaching-materials"])


# ============ 请求/响应模式 ============

class TeachingMaterialGenerateRequest(BaseModel):
    """生成教学材料请求"""
    poetry_id: UUID = Field(..., description="诗词ID")
    material_type: str = Field(..., description="材料类型")
    custom_requirements: Optional[str] = Field(None, description="用户自定义要求")
    
    class Config:
        json_schema_extra = {
            "example": {
                "poetry_id": "123e4567-e89b-12d3-a456-426614174000",
                "material_type": "appreciation",
                "custom_requirements": "请用适合小学生理解的语言"
            }
        }


class BatchMaterialGenerateRequest(BaseModel):
    """批量生成教学材料请求"""
    poetry_id: UUID = Field(..., description="诗词ID")
    material_types: List[str] = Field(..., description="材料类型列表")
    custom_requirements: Optional[str] = Field(None, description="用户自定义要求")
    
    class Config:
        json_schema_extra = {
            "example": {
                "poetry_id": "123e4567-e89b-12d3-a456-426614174000",
                "material_types": ["appreciation", "imagery_analysis", "theme_analysis"],
                "custom_requirements": "请用适合小学生理解的语言，多举具体例子"
            }
        }


class TeachingMaterialUpdateRequest(BaseModel):
    """更新教学材料请求"""
    title: Optional[str] = Field(None, description="材料标题")
    content: Optional[str] = Field(None, description="材料内容")
    
    class Config:
        json_schema_extra = {
            "example": {
                "title": "《静夜思》诗歌鉴赏",
                "content": "这是一首描写思乡之情的经典诗作..."
            }
        }


class MaterialOptimizeRequest(BaseModel):
    """优化教学材料请求"""
    material_id: UUID = Field(..., description="材料ID")
    optimization_requirements: str = Field(..., description="优化要求")
    
    class Config:
        json_schema_extra = {
            "example": {
                "material_id": "123e4567-e89b-12d3-a456-426614174000",
                "optimization_requirements": "语言更加生动，增加具体例子，适合小学生理解"
            }
        }


class TeachingMaterialResponse(BaseModel):
    """教学材料响应"""
    id: UUID
    poetry_id: UUID
    material_type: str
    type_display_name: str
    title: str
    content: str
    user_id: UUID
    created_at: str
    poetry_title: Optional[str] = None
    
    class Config:
        from_attributes = True


class TaskTriggerResponse(BaseModel):
    """任务触发响应"""
    message: str
    task_id: str
    ai_task_id: str
    poetry_id: UUID
    material_type: Optional[str] = None
    material_types: Optional[List[str]] = None


class MaterialTypesResponse(BaseModel):
    """材料类型列表响应"""
    types: List[dict]


# ============ API端点 ============

@router.get("/types", response_model=MaterialTypesResponse)
async def get_material_types():
    """
    获取所有支持的教学材料类型
    
    Returns:
        材料类型列表及其显示名称
    """
    types = []
    for material_type in MaterialType.get_all_types():
        types.append({
            "value": material_type,
            "label": MaterialType.get_type_display_name(material_type)
        })
    
    return MaterialTypesResponse(types=types)


@router.post("", response_model=TaskTriggerResponse, status_code=status.HTTP_202_ACCEPTED)
@limiter.limit(RateLimits.AI_GENERATE_MATERIAL)
@require_role("teacher")
async def create_teaching_material(
    fastapi_request: FastAPIRequest,
    request: TeachingMaterialGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    生成教学材料（异步任务）
    
    触发Celery异步任务生成指定类型的教学材料。
    任务完成后会通过WebSocket推送通知。
    
    速率限制：每小时最多10次
    
    Args:
        request: 生成请求，包含诗词ID和材料类型
        current_user: 当前登录用户（教师）
        db: 数据库会话
        
    Returns:
        任务触发响应，包含任务ID
        
    Raises:
        HTTPException 404: 诗词不存在或无权访问
        HTTPException 400: 材料类型无效或已存在
    """
    # 验证材料类型
    if request.material_type not in MaterialType.get_all_types():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"无效的材料类型: {request.material_type}。支持的类型: {', '.join(MaterialType.get_all_types())}"
        )
    
    # 验证诗词存在（允许访问自己的诗词或公共诗词）
    poetry = db.query(Poetry).filter(
        Poetry.id == request.poetry_id,
        or_(
            Poetry.user_id == current_user.id,
            Poetry.is_public == True
        )
    ).first()
    
    if not poetry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="诗词不存在或您无权访问"
        )
    
    # 检查是否已存在相同类型的材料
    existing_material = db.query(TeachingMaterial).filter(
        TeachingMaterial.poetry_id == request.poetry_id,
        TeachingMaterial.material_type == request.material_type,
        TeachingMaterial.user_id == current_user.id
    ).first()
    
    if existing_material:
        logger.warning(
            f"Material already exists for poetry {request.poetry_id}, "
            f"type {request.material_type}, user {current_user.id}"
        )
        # 可以选择返回已存在的材料，或者重新生成
        # 这里选择允许重新生成
    
    # 创建AI任务记录
    ai_task = AITask(
        task_type="teaching_material",
        user_id=current_user.id,
        status=TaskStatus.PENDING,
        input_data={
            "poetry_id": str(request.poetry_id),
            "material_type": request.material_type,
            "poetry_title": poetry.title
        }
    )
    db.add(ai_task)
    db.commit()
    db.refresh(ai_task)
    
    # 触发Celery异步任务
    task = generate_teaching_material.delay(
        user_id=str(current_user.id),
        poetry_id=str(request.poetry_id),
        material_type=request.material_type,
        ai_task_id=str(ai_task.id),
        custom_requirements=request.custom_requirements
    )
    
    # 更新AI任务记录的Celery任务ID
    ai_task.celery_task_id = task.id
    db.commit()
    
    logger.info(
        f"Teaching material generation task triggered: "
        f"task_id={task.id}, ai_task_id={ai_task.id}, "
        f"poetry_id={request.poetry_id}, material_type={request.material_type}"
    )
    
    return TaskTriggerResponse(
        message="教学材料生成任务已启动，请稍候...",
        task_id=task.id,
        ai_task_id=str(ai_task.id),
        poetry_id=request.poetry_id,
        material_type=request.material_type
    )


@router.post("/batch", response_model=TaskTriggerResponse, status_code=status.HTTP_202_ACCEPTED)
@limiter.limit(RateLimits.AI_GENERATE_MATERIAL)
@require_role("teacher")
async def create_multiple_materials(
    request: FastAPIRequest,
    batch_request: BatchMaterialGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    批量生成多种类型的教学材料（异步任务）
    
    一次性生成多种类型的教学材料，适合快速准备教学资源。
    
    速率限制：每小时最多10次
    
    Args:
        request: 批量生成请求，包含诗词ID和材料类型列表
        current_user: 当前登录用户（教师）
        db: 数据库会话
        
    Returns:
        任务触发响应
        
    Raises:
        HTTPException 404: 诗词不存在或无权访问
        HTTPException 400: 材料类型列表为空或包含无效类型
    """
    # 验证材料类型列表
    if not batch_request.material_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="材料类型列表不能为空"
        )
    
    invalid_types = [
        t for t in batch_request.material_types
        if t not in MaterialType.get_all_types()
    ]
    if invalid_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"无效的材料类型: {', '.join(invalid_types)}"
        )
    
    # 验证诗词存在（允许访问自己的诗词或公共诗词）
    poetry = db.query(Poetry).filter(
        Poetry.id == batch_request.poetry_id,
        or_(
            Poetry.user_id == current_user.id,
            Poetry.is_public == True
        )
    ).first()
    
    if not poetry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="诗词不存在或您无权访问"
        )
    
    # 创建AI任务记录
    ai_task = AITask(
        task_type="teaching_material_batch",
        user_id=current_user.id,
        status=TaskStatus.PENDING,
        input_data={
            "poetry_id": str(batch_request.poetry_id),
            "material_types": batch_request.material_types,
            "poetry_title": poetry.title,
            "total_types": len(batch_request.material_types)
        }
    )
    db.add(ai_task)
    db.commit()
    db.refresh(ai_task)
    
    # 触发Celery异步任务
    task = generate_multiple_materials.delay(
        user_id=str(current_user.id),
        poetry_id=str(batch_request.poetry_id),
        material_types=batch_request.material_types,
        ai_task_id=str(ai_task.id),
        custom_requirements=batch_request.custom_requirements
    )
    
    # 更新AI任务记录的Celery任务ID
    ai_task.celery_task_id = task.id
    db.commit()
    
    logger.info(
        f"Batch material generation task triggered: "
        f"task_id={task.id}, ai_task_id={ai_task.id}, "
        f"poetry_id={batch_request.poetry_id}, types={batch_request.material_types}"
    )
    
    return TaskTriggerResponse(
        message=f"批量生成任务已启动，将生成{len(batch_request.material_types)}种教学材料...",
        task_id=task.id,
        ai_task_id=str(ai_task.id),
        poetry_id=batch_request.poetry_id,
        material_types=batch_request.material_types
    )


@router.get("", response_model=List[TeachingMaterialResponse])
async def get_teaching_materials(
    poetry_id: Optional[UUID] = Query(None, description="按诗词ID筛选"),
    material_type: Optional[str] = Query(None, description="按材料类型筛选"),
    limit: int = Query(50, ge=1, le=100, description="返回数量限制"),
    offset: int = Query(0, ge=0, description="偏移量"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    查询教学材料列表
    
    支持按诗词ID和材料类型筛选，返回当前用户创建的教学材料。
    
    Args:
        poetry_id: 诗词ID（可选）
        material_type: 材料类型（可选）
        limit: 返回数量限制
        offset: 偏移量
        current_user: 当前登录用户
        db: 数据库会话
        
    Returns:
        教学材料列表
    """
    query = db.query(TeachingMaterial).filter(
        TeachingMaterial.user_id == current_user.id
    )
    
    # 按诗词ID筛选
    if poetry_id:
        query = query.filter(TeachingMaterial.poetry_id == poetry_id)
    
    # 按材料类型筛选
    if material_type:
        if material_type not in MaterialType.get_all_types():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"无效的材料类型: {material_type}"
            )
        query = query.filter(TeachingMaterial.material_type == material_type)
    
    # 按创建时间倒序排列
    query = query.order_by(TeachingMaterial.created_at.desc())
    
    # 分页
    materials = query.offset(offset).limit(limit).all()
    
    # 构建响应
    results = []
    for material in materials:
        poetry = db.query(Poetry).filter(Poetry.id == material.poetry_id).first()
        results.append(TeachingMaterialResponse(
            id=material.id,
            poetry_id=material.poetry_id,
            material_type=material.material_type,
            type_display_name=MaterialType.get_type_display_name(material.material_type),
            title=material.title,
            content=material.content,
            user_id=material.user_id,
            created_at=material.created_at.isoformat(),
            poetry_title=poetry.title if poetry else None
        ))
    
    return results


@router.get("/{material_id}", response_model=TeachingMaterialResponse)
async def get_teaching_material(
    material_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取教学材料详情
    
    Args:
        material_id: 教学材料ID
        current_user: 当前登录用户
        db: 数据库会话
        
    Returns:
        教学材料详情
        
    Raises:
        HTTPException 404: 教学材料不存在或无权访问
    """
    material = db.query(TeachingMaterial).filter(
        TeachingMaterial.id == material_id,
        TeachingMaterial.user_id == current_user.id
    ).first()
    
    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="教学材料不存在或您无权访问"
        )
    
    poetry = db.query(Poetry).filter(Poetry.id == material.poetry_id).first()
    
    return TeachingMaterialResponse(
        id=material.id,
        poetry_id=material.poetry_id,
        material_type=material.material_type,
        type_display_name=MaterialType.get_type_display_name(material.material_type),
        title=material.title,
        content=material.content,
        user_id=material.user_id,
        created_at=material.created_at.isoformat(),
        poetry_title=poetry.title if poetry else None
    )


@router.put("/{material_id}", response_model=TeachingMaterialResponse)
async def update_teaching_material(
    material_id: UUID,
    request: TeachingMaterialUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    更新教学材料
    
    Args:
        material_id: 教学材料ID
        request: 更新请求
        current_user: 当前登录用户
        db: 数据库会话
        
    Returns:
        更新后的教学材料
        
    Raises:
        HTTPException 404: 教学材料不存在或无权访问
    """
    material = db.query(TeachingMaterial).filter(
        TeachingMaterial.id == material_id,
        TeachingMaterial.user_id == current_user.id
    ).first()
    
    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="教学材料不存在或您无权访问"
        )
    
    # 更新字段
    if request.title is not None:
        material.title = request.title
    if request.content is not None:
        material.content = request.content
    
    material.updated_at = datetime.now()
    db.commit()
    db.refresh(material)
    
    logger.info(f"Teaching material updated: {material_id} by user {current_user.id}")
    
    poetry = db.query(Poetry).filter(Poetry.id == material.poetry_id).first()
    
    return TeachingMaterialResponse(
        id=material.id,
        poetry_id=material.poetry_id,
        material_type=material.material_type,
        type_display_name=MaterialType.get_type_display_name(material.material_type),
        title=material.title,
        content=material.content,
        user_id=material.user_id,
        created_at=material.created_at.isoformat(),
        poetry_title=poetry.title if poetry else None
    )


@router.delete("/{material_id}", response_model=MessageResponse)
async def delete_teaching_material(
    material_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    删除教学材料
    
    Args:
        material_id: 教学材料ID
        current_user: 当前登录用户
        db: 数据库会话
        
    Returns:
        删除成功消息
        
    Raises:
        HTTPException 404: 教学材料不存在或无权访问
    """
    material = db.query(TeachingMaterial).filter(
        TeachingMaterial.id == material_id,
        TeachingMaterial.user_id == current_user.id
    ).first()
    
    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="教学材料不存在或您无权访问"
        )
    
    material_title = material.title
    db.delete(material)
    db.commit()
    
    logger.info(f"Teaching material deleted: {material_id} by user {current_user.id}")
    
    return MessageResponse(message=f"教学材料《{material_title}》已删除")


@router.get("/poetry/{poetry_id}/summary")
async def get_poetry_materials_summary(
    poetry_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取指定诗词的教学材料汇总
    
    返回该诗词已生成的材料类型和数量统计。
    
    Args:
        poetry_id: 诗词ID
        current_user: 当前登录用户
        db: 数据库会话
        
    Returns:
        材料汇总信息
        
    Raises:
        HTTPException 404: 诗词不存在或无权访问
    """
    # 验证诗词存在且属于当前用户
    poetry = db.query(Poetry).filter(
        Poetry.id == poetry_id,
        Poetry.user_id == current_user.id
    ).first()
    
    if not poetry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="诗词不存在或您无权访问"
        )
    
    # 查询该诗词的所有教学材料
    materials = db.query(TeachingMaterial).filter(
        TeachingMaterial.poetry_id == poetry_id,
        TeachingMaterial.user_id == current_user.id
    ).all()
    
    # 统计各类型材料
    type_counts = {}
    for material in materials:
        type_counts[material.material_type] = type_counts.get(material.material_type, 0) + 1
    
    # 构建响应
    all_types = MaterialType.get_all_types()
    summary = {
        "poetry_id": str(poetry_id),
        "poetry_title": poetry.title,
        "total_materials": len(materials),
        "material_types": []
    }
    
    for material_type in all_types:
        summary["material_types"].append({
            "type": material_type,
            "display_name": MaterialType.get_type_display_name(material_type),
            "count": type_counts.get(material_type, 0),
            "generated": material_type in type_counts
        })
    
    return summary


@router.post("/optimize", response_model=TeachingMaterialResponse)
@limiter.limit(RateLimits.AI_GENERATE_MATERIAL)
@require_role("teacher")
async def optimize_teaching_material(
    request: FastAPIRequest,
    optimize_request: MaterialOptimizeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    优化教学材料内容
    
    基于已有内容和用户要求，使用AI对教学材料进行优化改进。
    
    速率限制：每小时最多10次
    
    Args:
        optimize_request: 优化请求，包含材料ID和优化要求
        current_user: 当前登录用户（教师）
        db: 数据库会话
        
    Returns:
        优化后的教学材料
        
    Raises:
        HTTPException 404: 教学材料不存在或无权访问
        HTTPException 400: 优化要求为空
    """
    # 验证材料存在且属于当前用户
    material = db.query(TeachingMaterial).filter(
        TeachingMaterial.id == optimize_request.material_id,
        TeachingMaterial.user_id == current_user.id
    ).first()
    
    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="教学材料不存在或您无权访问"
        )
    
    if not optimize_request.optimization_requirements.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="优化要求不能为空"
        )
    
    # 获取诗词信息
    poetry = db.query(Poetry).filter(Poetry.id == material.poetry_id).first()
    if not poetry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="关联的诗词不存在"
        )
    
    try:
        # 获取AI调度器
        from ai_scheduler import AITaskScheduler, call_ai_service_with_retry
        scheduler = AITaskScheduler(db)
        
        # 构建优化Prompt
        optimize_prompt = f"""
请基于以下教学材料进行优化改进：

原始诗词信息：
标题：{poetry.title}
作者：{poetry.author}
朝代：{poetry.dynasty or '未知'}
内容：
{poetry.content}

当前教学材料：
类型：{MaterialType.get_type_display_name(material.material_type)}
标题：{material.title}
内容：
{material.content}

优化要求：
{optimize_request.optimization_requirements}

请根据优化要求对教学材料进行改进，保持原有的结构和核心内容，但要：
1. 根据用户要求调整语言风格和难度
2. 增加或调整具体例子和说明
3. 改善表达方式和逻辑结构
4. 确保内容准确性和教学实用性

请直接输出优化后的完整教学材料内容，使用Markdown格式。
"""
        
        # 调用AI服务
        adapter = scheduler.get_active_adapter(current_user.id, 'text_generation')
        optimized_content = call_ai_service_with_retry(
            adapter,
            'generate_text',
            optimize_prompt,
            max_retries=3
        )
        
        # 更新材料内容
        material.content = optimized_content
        material.updated_at = datetime.now()
        db.commit()
        db.refresh(material)
        
        logger.info(f"Teaching material optimized: {material.id} by user {current_user.id}")
        
        return TeachingMaterialResponse(
            id=material.id,
            poetry_id=material.poetry_id,
            material_type=material.material_type,
            type_display_name=MaterialType.get_type_display_name(material.material_type),
            title=material.title,
            content=material.content,
            user_id=material.user_id,
            created_at=material.created_at.isoformat(),
            poetry_title=poetry.title
        )
        
    except Exception as e:
        logger.error(f"Material optimization failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"优化失败: {str(e)}"
        )
