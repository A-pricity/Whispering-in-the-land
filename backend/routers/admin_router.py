"""
管理员路由（演示RBAC使用）
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional
import logging

from database import get_db
from models import User, UserRole, GradeLevelData, TextbookVersion, Poetry
from schemas import (
    UserResponse, MessageResponse, PaginatedResponse,
    GradeLevelDataCreate, GradeLevelDataUpdate, GradeLevelDataResponse,
    TextbookVersionCreate, TextbookVersionUpdate, TextbookVersionResponse
)
from auth import get_current_user, require_admin
from rbac_utils import require_admin_only, can_manage_user
from uuid import UUID

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/users")
def get_all_users(
    role: Optional[UserRole] = Query(None, description="按角色筛选"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页记录数"),
    search: Optional[str] = Query(None, description="搜索用户名或邮箱"),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    获取所有用户列表（仅管理员）
    
    管理员可以查看系统中的所有用户，支持分页、筛选和搜索
    
    - **role**: 按角色筛选（可选）
    - **page**: 页码（从1开始）
    - **page_size**: 每页记录数
    - **search**: 搜索用户名或邮箱
    """
    # 构建查询
    query = db.query(User)
    
    # 按角色筛选
    if role:
        query = query.filter(User.role == role)
    
    # 搜索
    if search:
        search_pattern = f"%{search}%"
        query = query.filter(
            (User.username.ilike(search_pattern)) | 
            (User.email.ilike(search_pattern))
        )
    
    # 计算总数
    total = query.count()
    
    # 计算总页数
    pages = (total + page_size - 1) // page_size
    
    # 分页
    skip = (page - 1) * page_size
    users = query.offset(skip).limit(page_size).all()
    
    logger.info(f"Admin {current_user.username} retrieved {len(users)} users (page {page}/{pages})")
    
    return {
        "items": [UserResponse.model_validate(user) for user in users],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": pages
    }


@router.get("/users/{user_id}", response_model=UserResponse)
def get_user_by_id(
    user_id: str,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    获取指定用户信息（仅管理员）
    
    管理员可以查看任何用户的详细信息
    
    - **user_id**: 用户ID
    """
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    logger.info(f"Admin {current_user.username} retrieved user {user.username}")
    
    return user


@router.put("/users/{user_id}/role", response_model=UserResponse)
def update_user_role(
    user_id: str,
    new_role: UserRole,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    修改用户角色（仅管理员）
    
    管理员可以修改任何用户的角色
    
    - **user_id**: 用户ID
    - **new_role**: 新角色
    """
    # 查找目标用户
    target_user = db.query(User).filter(User.id == user_id).first()
    
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    # 防止管理员修改自己的角色
    if target_user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能修改自己的角色"
        )
    
    # 更新角色
    old_role = target_user.role
    target_user.role = new_role
    
    try:
        db.commit()
        db.refresh(target_user)
        
        logger.info(
            f"Admin {current_user.username} changed user {target_user.username} "
            f"role from {old_role} to {new_role}"
        )
        
        return target_user
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating user role: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="角色更新失败"
        )


@router.post("/users/{user_id}/reset-password", response_model=MessageResponse)
def reset_user_password(
    user_id: str,
    new_password: str = Query(..., min_length=6, description="新密码（至少6位）"),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    重置用户密码（仅管理员）
    
    管理员可以重置任何用户的密码
    
    - **user_id**: 用户ID
    - **new_password**: 新密码（至少6位）
    """
    from auth import hash_password
    
    # 查找目标用户
    target_user = db.query(User).filter(User.id == user_id).first()
    
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    try:
        # 重置密码
        target_user.password_hash = hash_password(new_password)
        db.commit()
        
        logger.info(
            f"Admin {current_user.username} reset password for user {target_user.username}"
        )
        
        return MessageResponse(message=f"用户 {target_user.username} 的密码已重置")
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error resetting user password: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="重置密码失败"
        )


@router.delete("/users/{user_id}", response_model=MessageResponse)
def delete_user(
    user_id: str,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    删除用户（仅管理员）
    
    管理员可以删除任何用户及其关联数据
    
    - **user_id**: 用户ID
    """
    # 查找目标用户
    target_user = db.query(User).filter(User.id == user_id).first()
    
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    # 防止管理员删除自己
    if target_user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能删除自己的账户"
        )
    
    try:
        username = target_user.username
        db.delete(target_user)
        db.commit()
        
        logger.info(f"Admin {current_user.username} deleted user {username}")
        
        return MessageResponse(message=f"用户 {username} 已删除")
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="删除用户失败"
        )


@router.get("/stats", response_model=dict)
def get_system_stats(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    获取系统统计数据（仅管理员）
    
    返回系统的整体统计信息
    """
    from models import Class, Poetry, Quiz, TeachingMaterial
    
    # 统计各类数据
    stats = {
        "total_users": db.query(User).count(),
        "total_teachers": db.query(User).filter(User.role == UserRole.TEACHER).count(),
        "total_students": db.query(User).filter(User.role == UserRole.STUDENT).count(),
        "total_classes": db.query(Class).count(),
        "total_poetry": db.query(Poetry).count(),
        "total_teaching_materials": db.query(TeachingMaterial).count(),
        "total_quizzes": db.query(Quiz).count(),
    }
    
    logger.info(f"Admin {current_user.username} retrieved system stats")
    
    return stats


# ============ 学段数据管理 ============

@router.get("/grade-levels", response_model=list[GradeLevelDataResponse])
def get_grade_levels(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    获取所有学段数据（仅管理员）
    
    返回系统中定义的所有学段，按order排序
    """
    grade_levels = db.query(GradeLevelData).order_by(GradeLevelData.order).all()
    
    logger.info(f"Admin {current_user.username} retrieved {len(grade_levels)} grade levels")
    
    return grade_levels


@router.post("/grade-levels", response_model=GradeLevelDataResponse, status_code=status.HTTP_201_CREATED)
def create_grade_level(
    grade_level_data: GradeLevelDataCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    创建学段数据（仅管理员）
    
    - **name**: 学段名称（英文标识，如primary、middle、high）
    - **display_name**: 学段显示名称（如小学、初中、高中）
    - **order**: 排序顺序
    """
    # 检查名称是否已存在
    existing = db.query(GradeLevelData).filter(GradeLevelData.name == grade_level_data.name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"学段名称 '{grade_level_data.name}' 已存在"
        )
    
    try:
        grade_level = GradeLevelData(
            name=grade_level_data.name,
            display_name=grade_level_data.display_name,
            order=grade_level_data.order
        )
        
        db.add(grade_level)
        db.commit()
        db.refresh(grade_level)
        
        logger.info(f"Admin {current_user.username} created grade level {grade_level.name}")
        
        return grade_level
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating grade level: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="创建学段数据失败"
        )


@router.put("/grade-levels/{grade_level_id}", response_model=GradeLevelDataResponse)
def update_grade_level(
    grade_level_id: UUID,
    grade_level_data: GradeLevelDataUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    更新学段数据（仅管理员）
    
    - **grade_level_id**: 学段ID
    - **display_name**: 新的显示名称（可选）
    - **order**: 新的排序顺序（可选）
    """
    grade_level = db.query(GradeLevelData).filter(GradeLevelData.id == grade_level_id).first()
    
    if not grade_level:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="学段数据不存在"
        )
    
    try:
        # 更新字段
        update_data = grade_level_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(grade_level, field, value)
        
        db.commit()
        db.refresh(grade_level)
        
        logger.info(f"Admin {current_user.username} updated grade level {grade_level.name}")
        
        return grade_level
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating grade level: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新学段数据失败"
        )


@router.delete("/grade-levels/{grade_level_id}", response_model=MessageResponse)
def delete_grade_level(
    grade_level_id: UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    删除学段数据（仅管理员）
    
    删除前会检查是否有诗词关联此学段
    
    - **grade_level_id**: 学段ID
    """
    grade_level = db.query(GradeLevelData).filter(GradeLevelData.id == grade_level_id).first()
    
    if not grade_level:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="学段数据不存在"
        )
    
    # 检查是否有诗词使用此学段（通过枚举值比较）
    from models import GradeLevel
    poetry_count = db.query(Poetry).filter(
        Poetry.grade_level == GradeLevel[grade_level.name.upper()]
    ).count()
    
    if poetry_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"无法删除：有 {poetry_count} 首诗词关联此学段"
        )
    
    try:
        name = grade_level.name
        db.delete(grade_level)
        db.commit()
        
        logger.info(f"Admin {current_user.username} deleted grade level {name}")
        
        return MessageResponse(message=f"学段 '{name}' 已删除")
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting grade level: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="删除学段数据失败"
        )


# ============ 教材版本数据管理 ============

@router.get("/textbook-versions", response_model=list[TextbookVersionResponse])
def get_textbook_versions(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    获取所有教材版本数据（仅管理员）
    
    返回系统中定义的所有教材版本
    """
    textbook_versions = db.query(TextbookVersion).order_by(TextbookVersion.name).all()
    
    logger.info(f"Admin {current_user.username} retrieved {len(textbook_versions)} textbook versions")
    
    return textbook_versions


@router.post("/textbook-versions", response_model=TextbookVersionResponse, status_code=status.HTTP_201_CREATED)
def create_textbook_version(
    textbook_data: TextbookVersionCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    创建教材版本数据（仅管理员）
    
    - **name**: 教材版本名称（英文标识，如renjiao、beishida）
    - **display_name**: 教材版本显示名称（如人教版、北师大版）
    - **publisher**: 出版社（可选）
    """
    # 检查名称是否已存在
    existing = db.query(TextbookVersion).filter(TextbookVersion.name == textbook_data.name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"教材版本名称 '{textbook_data.name}' 已存在"
        )
    
    try:
        textbook_version = TextbookVersion(
            name=textbook_data.name,
            display_name=textbook_data.display_name,
            publisher=textbook_data.publisher
        )
        
        db.add(textbook_version)
        db.commit()
        db.refresh(textbook_version)
        
        logger.info(f"Admin {current_user.username} created textbook version {textbook_version.name}")
        
        return textbook_version
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating textbook version: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="创建教材版本数据失败"
        )


@router.put("/textbook-versions/{textbook_id}", response_model=TextbookVersionResponse)
def update_textbook_version(
    textbook_id: UUID,
    textbook_data: TextbookVersionUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    更新教材版本数据（仅管理员）
    
    - **textbook_id**: 教材版本ID
    - **display_name**: 新的显示名称（可选）
    - **publisher**: 新的出版社（可选）
    """
    textbook_version = db.query(TextbookVersion).filter(TextbookVersion.id == textbook_id).first()
    
    if not textbook_version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="教材版本数据不存在"
        )
    
    try:
        # 更新字段
        update_data = textbook_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(textbook_version, field, value)
        
        db.commit()
        db.refresh(textbook_version)
        
        logger.info(f"Admin {current_user.username} updated textbook version {textbook_version.name}")
        
        return textbook_version
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating textbook version: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新教材版本数据失败"
        )


@router.delete("/textbook-versions/{textbook_id}", response_model=MessageResponse)
def delete_textbook_version(
    textbook_id: UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    删除教材版本数据（仅管理员）
    
    删除前会检查是否有诗词关联此教材版本
    
    - **textbook_id**: 教材版本ID
    """
    textbook_version = db.query(TextbookVersion).filter(TextbookVersion.id == textbook_id).first()
    
    if not textbook_version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="教材版本数据不存在"
        )
    
    # 检查是否有诗词使用此教材版本
    poetry_count = db.query(Poetry).filter(
        Poetry.textbook_version == textbook_version.name
    ).count()
    
    if poetry_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"无法删除：有 {poetry_count} 首诗词关联此教材版本"
        )
    
    try:
        name = textbook_version.name
        db.delete(textbook_version)
        db.commit()
        
        logger.info(f"Admin {current_user.username} deleted textbook version {name}")
        
        return MessageResponse(message=f"教材版本 '{name}' 已删除")
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting textbook version: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="删除教材版本数据失败"
        )
