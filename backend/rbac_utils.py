"""
基于角色的访问控制（RBAC）工具函数
"""
from typing import Optional, Callable
from uuid import UUID
from functools import wraps
from fastapi import HTTPException, status, Depends
from sqlalchemy.orm import Session

from models import User, UserRole, Class, Poetry, Syllabus, TeachingMaterial, Exercise


def verify_class_ownership(
    db: Session,
    class_id: UUID,
    teacher: User
) -> None:
    """
    验证班级所有权（教师只能管理自己的班级）
    
    Args:
        db: 数据库会话
        class_id: 班级ID
        teacher: 教师用户
        
    Raises:
        HTTPException: 无权访问或班级不存在
    """
    # 管理员可以访问所有班级
    if teacher.role == UserRole.ADMIN:
        return
    
    # 查询班级
    class_obj = db.query(Class).filter(Class.id == class_id).first()
    
    if not class_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="班级不存在"
        )
    
    # 验证所有权
    if class_obj.teacher_id != teacher.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权访问此班级"
        )


def verify_poetry_ownership(
    db: Session,
    poetry_id: UUID,
    user: User
) -> None:
    """
    验证诗词所有权（用户只能访问自己的诗词）
    
    Args:
        db: 数据库会话
        poetry_id: 诗词ID
        user: 当前用户
        
    Raises:
        HTTPException: 无权访问或诗词不存在
    """
    # 管理员可以访问所有诗词
    if user.role == UserRole.ADMIN:
        return
    
    # 查询诗词
    poetry = db.query(Poetry).filter(Poetry.id == poetry_id).first()
    
    if not poetry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="诗词不存在"
        )
    
    # 验证所有权
    if poetry.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权访问此诗词"
        )


def verify_syllabus_ownership(
    db: Session,
    syllabus_id: UUID,
    user: User
) -> None:
    """
    验证教学大纲所有权
    
    Args:
        db: 数据库会话
        syllabus_id: 大纲ID
        user: 当前用户
        
    Raises:
        HTTPException: 无权访问或大纲不存在
    """
    # 管理员可以访问所有大纲
    if user.role == UserRole.ADMIN:
        return
    
    # 查询大纲
    syllabus = db.query(Syllabus).filter(Syllabus.id == syllabus_id).first()
    
    if not syllabus:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="教学大纲不存在"
        )
    
    # 验证所有权
    if syllabus.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权访问此教学大纲"
        )


def verify_teaching_material_ownership(
    db: Session,
    material_id: UUID,
    user: User
) -> None:
    """
    验证教学材料所有权
    
    Args:
        db: 数据库会话
        material_id: 教学材料ID
        user: 当前用户
        
    Raises:
        HTTPException: 无权访问或材料不存在
    """
    # 管理员可以访问所有材料
    if user.role == UserRole.ADMIN:
        return
    
    # 查询教学材料
    material = db.query(TeachingMaterial).filter(
        TeachingMaterial.id == material_id
    ).first()
    
    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="教学材料不存在"
        )
    
    # 验证所有权
    if material.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权访问此教学材料"
        )


def verify_exercise_ownership(
    db: Session,
    exercise_id: UUID,
    user: User
) -> None:
    """
    验证练习题所有权
    
    Args:
        db: 数据库会话
        exercise_id: 练习题ID
        user: 当前用户
        
    Raises:
        HTTPException: 无权访问或练习题不存在
    """
    # 管理员可以访问所有练习题
    if user.role == UserRole.ADMIN:
        return
    
    # 查询练习题
    exercise = db.query(Exercise).filter(Exercise.id == exercise_id).first()
    
    if not exercise:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="练习题不存在"
        )
    
    # 验证所有权
    if exercise.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权访问此练习题"
        )


def get_user_filtered_query(
    query,
    user: User,
    user_id_field
):
    """
    为查询添加用户过滤（数据隔离）
    
    管理员可以看到所有数据，其他用户只能看到自己的数据
    
    Args:
        query: SQLAlchemy查询对象
        user: 当前用户
        user_id_field: 用户ID字段
        
    Returns:
        过滤后的查询对象
    """
    # 管理员可以访问所有数据
    if user.role == UserRole.ADMIN:
        return query
    
    # 其他用户只能访问自己的数据
    return query.filter(user_id_field == user.id)


def can_manage_user(current_user: User, target_user: User) -> bool:
    """
    检查当前用户是否可以管理目标用户
    
    Args:
        current_user: 当前用户
        target_user: 目标用户
        
    Returns:
        是否有权限管理
    """
    # 管理员可以管理所有用户
    if current_user.role == UserRole.ADMIN:
        return True
    
    # 用户只能管理自己
    return current_user.id == target_user.id


def require_teacher_or_admin(user: User) -> None:
    """
    要求用户是教师或管理员
    
    Args:
        user: 当前用户
        
    Raises:
        HTTPException: 权限不足
    """
    if user.role not in [UserRole.TEACHER, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="此功能仅限教师和管理员使用"
        )


def require_admin_only(user: User) -> None:
    """
    要求用户是管理员
    
    Args:
        user: 当前用户
        
    Raises:
        HTTPException: 权限不足
    """
    if user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="此功能仅限管理员使用"
        )


def require_role(*allowed_roles: UserRole):
    """
    角色权限装饰器
    
    用于限制API端点只能被特定角色访问
    
    Args:
        *allowed_roles: 允许访问的角色列表
        
    Returns:
        装饰器函数
        
    Example:
        @router.post("/admin/action")
        @require_role(UserRole.ADMIN)
        async def admin_action(current_user: User = Depends(get_current_user)):
            pass
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # 从kwargs中获取current_user
            current_user = kwargs.get('current_user')
            
            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="未授权访问"
                )
            
            if current_user.role not in allowed_roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="权限不足"
                )
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator
