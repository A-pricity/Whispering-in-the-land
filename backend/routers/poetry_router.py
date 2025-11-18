"""
诗词管理路由
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import or_, and_
from typing import Optional
import logging
from uuid import UUID

from database import get_db
from models import User, Poetry, TeachingMaterial, Exercise, UserRole, GradeLevel
from schemas import (
    PoetryCreate,
    PoetryUpdate,
    PoetryResponse,
    MessageResponse,
    PaginatedResponse,
    TeachingMaterialResponse,
    ExerciseResponse
)
from auth import get_current_user

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("", response_model=PoetryResponse, status_code=status.HTTP_201_CREATED)
def create_poetry(
    poetry_data: PoetryCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    创建诗词（手动添加）
    
    手动添加新的诗词到个人诗词库
    
    - **title**: 诗词标题
    - **author**: 作者
    - **dynasty**: 朝代（可选）
    - **content**: 诗词内容
    - **translation**: 翻译（可选）
    - **annotation**: 注释（可选）
    - **grade_level**: 学段（可选）
    - **textbook_version**: 教材版本（可选）
    - **semester**: 学期（可选）
    - **unit**: 单元/课文位置（可选）
    - **is_public**: 是否为公共诗词（仅管理员可设置为True）
    """
    try:
        # 非管理员不能创建公共诗词
        is_public = poetry_data.is_public if current_user.role == UserRole.ADMIN else False
        
        new_poetry = Poetry(
            title=poetry_data.title,
            author=poetry_data.author,
            dynasty=poetry_data.dynasty,
            content=poetry_data.content,
            translation=poetry_data.translation,
            annotation=poetry_data.annotation,
            grade_level=poetry_data.grade_level,
            textbook_version=poetry_data.textbook_version,
            semester=poetry_data.semester,
            unit=poetry_data.unit,
            is_public=is_public,
            user_id=current_user.id
        )
        
        db.add(new_poetry)
        db.commit()
        db.refresh(new_poetry)
        
        logger.info(
            f"Poetry created: {new_poetry.title} by user {current_user.username} "
            f"(ID: {new_poetry.id})"
        )
        
        # 触发成就检查（异步）
        try:
            import asyncio
            from achievement_service import trigger_achievement_check, AchievementService
            
            # 在同步函数中运行异步函数
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(
                trigger_achievement_check(
                    db,
                    current_user.id,
                    AchievementService.EVENT_POETRY_ADDED,
                    {"poetry_title": new_poetry.title}
                )
            )
            loop.close()
            logger.info(f"Achievement check triggered for poetry creation")
        except Exception as e:
            # 成就检查失败不影响主流程
            logger.warning(f"Failed to trigger achievement check: {e}")
        
        return new_poetry
        
    except IntegrityError as e:
        db.rollback()
        logger.error(f"Database integrity error during poetry creation: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="创建诗词失败，请检查输入信息"
        )
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating poetry: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="创建诗词失败"
        )


@router.get("/{poetry_id}", response_model=PoetryResponse)
def get_poetry_detail(
    poetry_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取诗词详情
    
    查询指定诗词的详细信息（用户自己的诗词或公共诗词）
    
    - **poetry_id**: 诗词ID
    """
    # 查询诗词：自己的诗词或公共诗词
    poetry = db.query(Poetry).filter(
        Poetry.id == poetry_id,
        or_(
            Poetry.user_id == current_user.id,
            Poetry.is_public == True
        )
    ).first()
    
    if not poetry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="诗词不存在或无权访问"
        )
    
    return poetry


@router.put("/{poetry_id}", response_model=PoetryResponse)
def update_poetry(
    poetry_id: UUID,
    poetry_update: PoetryUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    更新诗词信息
    
    更新指定诗词的标题、作者、内容等信息（管理员可编辑任何诗词，普通用户仅限自己的诗词）
    
    - **poetry_id**: 诗词ID
    - **title**: 新标题（可选）
    - **author**: 新作者（可选）
    - **dynasty**: 新朝代（可选）
    - **content**: 新内容（可选）
    - **translation**: 新翻译（可选）
    - **annotation**: 新注释（可选）
    - **grade_level**: 新学段（可选）
    - **textbook_version**: 新教材版本（可选）
    - **semester**: 新学期（可选）
    - **unit**: 新单元/课文位置（可选）
    - **is_public**: 是否为公共诗词（仅管理员可修改）
    """
    # 查询诗词
    # 管理员可以编辑任何诗词，普通用户只能编辑自己的诗词
    if current_user.role == UserRole.ADMIN:
        poetry = db.query(Poetry).filter(Poetry.id == poetry_id).first()
    else:
        poetry = db.query(Poetry).filter(
            Poetry.id == poetry_id,
            Poetry.user_id == current_user.id
        ).first()
    
    if not poetry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="诗词不存在或无权访问"
        )
    
    # 更新字段
    update_data = poetry_update.dict(exclude_unset=True)
    
    # 非管理员不能修改 is_public 字段
    if 'is_public' in update_data and current_user.role != UserRole.ADMIN:
        del update_data['is_public']
    
    for field, value in update_data.items():
        setattr(poetry, field, value)
    
    try:
        db.commit()
        db.refresh(poetry)
        
        logger.info(
            f"Poetry updated: {poetry.title} by user {current_user.username} "
            f"(ID: {poetry.id})"
        )
        
        return poetry
        
    except IntegrityError as e:
        db.rollback()
        logger.error(f"Database integrity error during poetry update: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="更新诗词失败，请检查输入信息"
        )
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating poetry: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新诗词失败"
        )


@router.delete("/{poetry_id}", response_model=MessageResponse)
def delete_poetry(
    poetry_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    删除诗词
    
    删除指定诗词及其关联的教学材料和练习题（管理员可删除任何诗词，普通用户仅限自己的诗词）
    
    - **poetry_id**: 诗词ID
    """
    # 查询诗词
    # 管理员可以删除任何诗词，普通用户只能删除自己的诗词
    if current_user.role == UserRole.ADMIN:
        poetry = db.query(Poetry).filter(Poetry.id == poetry_id).first()
    else:
        poetry = db.query(Poetry).filter(
            Poetry.id == poetry_id,
            Poetry.user_id == current_user.id
        ).first()
    
    if not poetry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="诗词不存在或无权访问"
        )
    
    try:
        # 由于设置了cascade="all, delete-orphan"，关联的教学材料和练习题会自动删除
        poetry_title = poetry.title
        db.delete(poetry)
        db.commit()
        
        logger.info(
            f"Poetry deleted: {poetry_title} by user {current_user.username} "
            f"(ID: {poetry_id})"
        )
        
        return MessageResponse(message=f"诗词《{poetry_title}》及其关联资源已删除")
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting poetry: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="删除诗词失败"
        )


@router.get("/{poetry_id}/resources", response_model=dict)
def get_poetry_resources(
    poetry_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取诗词关联的教学资源
    
    查询指定诗词关联的教学材料和练习题（用户自己的诗词或公共诗词）
    
    - **poetry_id**: 诗词ID
    """
    # 查询诗词，允许访问自己的诗词或公共诗词
    poetry = db.query(Poetry).filter(
        Poetry.id == poetry_id,
        or_(
            Poetry.user_id == current_user.id,
            Poetry.is_public == True
        )
    ).first()
    
    if not poetry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="诗词不存在或无权访问"
        )
    
    # 查询关联的教学材料
    teaching_materials = db.query(TeachingMaterial).filter(
        TeachingMaterial.poetry_id == poetry_id,
        TeachingMaterial.user_id == current_user.id
    ).all()
    
    # 查询关联的练习题
    exercises = db.query(Exercise).filter(
        Exercise.poetry_id == poetry_id,
        Exercise.user_id == current_user.id
    ).all()
    
    return {
        "poetry": PoetryResponse.from_orm(poetry),
        "teaching_materials": [
            TeachingMaterialResponse.from_orm(tm) for tm in teaching_materials
        ],
        "exercises": [
            ExerciseResponse.from_orm(ex) for ex in exercises
        ]
    }


@router.get("", response_model=PaginatedResponse)
def search_poetry(
    search: Optional[str] = Query(None, description="搜索关键词（标题、作者、朝代）"),
    grade_level: Optional[GradeLevel] = Query(None, description="学段筛选"),
    textbook_version: Optional[str] = Query(None, description="教材版本筛选"),
    author: Optional[str] = Query(None, description="作者筛选"),
    dynasty: Optional[str] = Query(None, description="朝代筛选"),
    semester: Optional[str] = Query(None, description="学期筛选"),
    my_poetry_only: bool = Query(False, description="仅查看自己的诗词"),
    public_only: bool = Query(False, description="仅查看公共诗词"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    诗词列表查询与检索
    
    支持分页、模糊搜索和多维度筛选
    默认显示：用户自己的诗词 + 所有公共诗词
    
    - **search**: 搜索关键词，在标题、作者、朝代中模糊匹配
    - **grade_level**: 按学段筛选（primary/middle/high）
    - **textbook_version**: 按教材版本筛选
    - **author**: 按作者筛选
    - **dynasty**: 按朝代筛选
    - **semester**: 按学期筛选
    - **my_poetry_only**: 是否仅查看自己的诗词（默认false）
    - **public_only**: 是否仅查看公共诗词（默认false）
    - **page**: 页码（从1开始）
    - **page_size**: 每页数量（1-100）
    """
    # 构建基础查询
    query = db.query(Poetry)
    
    # 数据权限控制
    if my_poetry_only:
        # 仅查看自己的诗词
        query = query.filter(Poetry.user_id == current_user.id)
    elif public_only:
        # 仅查看公共诗词
        query = query.filter(Poetry.is_public == True)
    else:
        # 默认：查看自己的诗词 + 公共诗词
        query = query.filter(
            or_(
                Poetry.user_id == current_user.id,
                Poetry.is_public == True
            )
        )
    
    # 模糊搜索：标题、作者、朝代
    if search:
        search_pattern = f"%{search}%"
        query = query.filter(
            or_(
                Poetry.title.ilike(search_pattern),
                Poetry.author.ilike(search_pattern),
                Poetry.dynasty.ilike(search_pattern)
            )
        )
    
    # 按学段筛选
    if grade_level:
        query = query.filter(Poetry.grade_level == grade_level)
    
    # 按教材版本筛选（模糊匹配）
    if textbook_version:
        query = query.filter(Poetry.textbook_version.ilike(f"%{textbook_version}%"))
    
    # 按作者筛选
    if author:
        query = query.filter(Poetry.author.ilike(f"%{author}%"))
    
    # 按朝代筛选
    if dynasty:
        query = query.filter(Poetry.dynasty.ilike(f"%{dynasty}%"))
    
    # 按学期筛选
    if semester:
        query = query.filter(Poetry.semester.ilike(f"%{semester}%"))
    
    # 计算总数
    total = query.count()
    
    # 计算总页数
    pages = (total + page_size - 1) // page_size if total > 0 else 0
    
    # 分页查询
    offset = (page - 1) * page_size
    poetry_list = query.order_by(Poetry.created_at.desc()).offset(offset).limit(page_size).all()
    
    # 转换为响应模型
    items = [PoetryResponse.from_orm(p) for p in poetry_list]
    
    logger.info(
        f"Poetry search by user {current_user.username}: "
        f"search={search}, grade_level={grade_level}, "
        f"page={page}, results={len(items)}/{total}"
    )
    
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=pages
    )
