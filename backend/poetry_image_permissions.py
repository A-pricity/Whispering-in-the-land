"""
诗词图像权限验证中间件
验证图像所有权、教师分享权限、删除权限等
"""
from typing import Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status, Depends
from uuid import UUID
import logging

from models import User, PoetryImage, Class, ClassMembership, UserRole, MembershipStatus
from database import get_db
from auth import get_current_user

logger = logging.getLogger(__name__)


class PoetryImagePermissions:
    """诗词图像权限验证器"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def check_image_ownership(self, image_id: UUID, user: User) -> PoetryImage:
        """
        验证图像所有权
        
        Args:
            image_id: 图像ID
            user: 当前用户
            
        Returns:
            图像对象
            
        Raises:
            HTTPException: 如果图像不存在或无权访问
        """
        image = self.db.query(PoetryImage).filter(
            PoetryImage.id == image_id
        ).first()
        
        if not image:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="图像不存在"
            )
        
        # 管理员可以访问所有图像
        if user.role == UserRole.ADMIN:
            return image
        
        # 检查是否为图像创建者
        if str(image.user_id) != str(user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问此图像"
            )
        
        return image
    
    def check_image_view_permission(self, image_id: UUID, user: User) -> PoetryImage:
        """
        验证图像查看权限（包括分享的图像）
        
        Args:
            image_id: 图像ID
            user: 当前用户
            
        Returns:
            图像对象
            
        Raises:
            HTTPException: 如果图像不存在或无权查看
        """
        image = self.db.query(PoetryImage).filter(
            PoetryImage.id == image_id
        ).first()
        
        if not image:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="图像不存在"
            )
        
        # 管理员可以查看所有图像
        if user.role == UserRole.ADMIN:
            return image
        
        # 图像创建者可以查看
        if str(image.user_id) == str(user.id):
            return image
        
        # 检查是否为公开图像
        if image.is_public:
            return image
        
        # 检查是否为班级分享图像且用户在该班级中
        if image.is_shared_to_class and image.class_id:
            membership = self.db.query(ClassMembership).filter(
                ClassMembership.class_id == image.class_id,
                ClassMembership.student_id == user.id,
                ClassMembership.status == MembershipStatus.APPROVED
            ).first()
            
            if membership:
                return image
            
            # 检查是否为班级教师
            class_obj = self.db.query(Class).filter(
                Class.id == image.class_id,
                Class.teacher_id == user.id
            ).first()
            
            if class_obj:
                return image
        
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权查看此图像"
        )
    
    def check_teacher_share_permission(self, user: User, class_id: UUID) -> Class:
        """
        验证教师分享权限
        
        Args:
            user: 当前用户
            class_id: 班级ID
            
        Returns:
            班级对象
            
        Raises:
            HTTPException: 如果不是教师或不是该班级的教师
        """
        # 检查用户角色
        if user.role not in [UserRole.TEACHER, UserRole.ADMIN]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="只有教师可以分享图像到班级"
            )
        
        # 管理员可以分享到任何班级
        if user.role == UserRole.ADMIN:
            class_obj = self.db.query(Class).filter(Class.id == class_id).first()
            if not class_obj:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="班级不存在"
                )
            return class_obj
        
        # 检查是否为该班级的教师
        class_obj = self.db.query(Class).filter(
            Class.id == class_id,
            Class.teacher_id == user.id
        ).first()
        
        if not class_obj:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="您不是该班级的教师，无法分享图像"
            )
        
        return class_obj
    
    def check_delete_permission(self, image_id: UUID, user: User) -> PoetryImage:
        """
        验证删除权限
        
        Args:
            image_id: 图像ID
            user: 当前用户
            
        Returns:
            图像对象
            
        Raises:
            HTTPException: 如果无权删除
        """
        image = self.db.query(PoetryImage).filter(
            PoetryImage.id == image_id
        ).first()
        
        if not image:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="图像不存在"
            )
        
        # 管理员可以删除所有图像
        if user.role == UserRole.ADMIN:
            return image
        
        # 只有图像创建者可以删除
        if str(image.user_id) != str(user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="只有图像创建者可以删除图像"
            )
        
        return image
    
    def check_update_permission(self, image_id: UUID, user: User) -> PoetryImage:
        """
        验证更新权限
        
        Args:
            image_id: 图像ID
            user: 当前用户
            
        Returns:
            图像对象
            
        Raises:
            HTTPException: 如果无权更新
        """
        # 更新权限与删除权限相同
        return self.check_delete_permission(image_id, user)
    
    def check_regeneration_permission(self, parent_image_id: UUID, user: User) -> PoetryImage:
        """
        验证图像再生成权限
        
        Args:
            parent_image_id: 父图像ID
            user: 当前用户
            
        Returns:
            父图像对象
            
        Raises:
            HTTPException: 如果无权基于该图像再生成
        """
        parent_image = self.db.query(PoetryImage).filter(
            PoetryImage.id == parent_image_id
        ).first()
        
        if not parent_image:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="父图像不存在"
            )
        
        # 管理员可以基于任何图像再生成
        if user.role == UserRole.ADMIN:
            return parent_image
        
        # 只有图像创建者可以基于该图像再生成
        if str(parent_image.user_id) != str(user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="只能基于自己创建的图像进行再生成"
            )
        
        return parent_image
    
    def get_user_accessible_images_query(self, user: User):
        """
        获取用户可访问的图像查询对象
        
        Args:
            user: 当前用户
            
        Returns:
            SQLAlchemy查询对象
        """
        # 管理员可以查看所有图像
        if user.role == UserRole.ADMIN:
            return self.db.query(PoetryImage)
        
        # 构建用户可访问的图像查询
        # 1. 用户自己创建的图像
        user_images = self.db.query(PoetryImage).filter(
            PoetryImage.user_id == user.id
        )
        
        # 2. 公开图像
        public_images = self.db.query(PoetryImage).filter(
            PoetryImage.is_public == True
        )
        
        # 3. 分享到用户所在班级的图像
        # 获取用户所在的班级ID列表
        user_class_ids = self.db.query(ClassMembership.class_id).filter(
            ClassMembership.student_id == user.id,
            ClassMembership.status == MembershipStatus.APPROVED
        ).subquery()
        
        # 如果用户是教师，还要包括自己教授的班级
        if user.role == UserRole.TEACHER:
            teacher_class_ids = self.db.query(Class.id).filter(
                Class.teacher_id == user.id
            ).subquery()
            
            shared_images = self.db.query(PoetryImage).filter(
                PoetryImage.is_shared_to_class == True,
                PoetryImage.class_id.in_(
                    self.db.query(user_class_ids.c.class_id).union(
                        self.db.query(teacher_class_ids.c.id)
                    )
                )
            )
        else:
            shared_images = self.db.query(PoetryImage).filter(
                PoetryImage.is_shared_to_class == True,
                PoetryImage.class_id.in_(user_class_ids)
            )
        
        # 合并查询
        return user_images.union(public_images).union(shared_images)


# 依赖注入函数

def require_image_ownership(
    image_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> PoetryImage:
    """
    依赖注入：要求图像所有权
    
    Args:
        image_id: 图像ID
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        图像对象
        
    Raises:
        HTTPException: 如果无权访问
    """
    permissions = PoetryImagePermissions(db)
    return permissions.check_image_ownership(image_id, current_user)


def require_image_view_permission(
    image_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> PoetryImage:
    """
    依赖注入：要求图像查看权限
    
    Args:
        image_id: 图像ID
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        图像对象
        
    Raises:
        HTTPException: 如果无权查看
    """
    permissions = PoetryImagePermissions(db)
    return permissions.check_image_view_permission(image_id, current_user)


def require_teacher_share_permission(
    class_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Class:
    """
    依赖注入：要求教师分享权限
    
    Args:
        class_id: 班级ID
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        班级对象
        
    Raises:
        HTTPException: 如果无权分享
    """
    permissions = PoetryImagePermissions(db)
    return permissions.check_teacher_share_permission(current_user, class_id)


def require_image_delete_permission(
    image_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> PoetryImage:
    """
    依赖注入：要求图像删除权限
    
    Args:
        image_id: 图像ID
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        图像对象
        
    Raises:
        HTTPException: 如果无权删除
    """
    permissions = PoetryImagePermissions(db)
    return permissions.check_delete_permission(image_id, current_user)


def require_image_update_permission(
    image_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> PoetryImage:
    """
    依赖注入：要求图像更新权限
    
    Args:
        image_id: 图像ID
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        图像对象
        
    Raises:
        HTTPException: 如果无权更新
    """
    permissions = PoetryImagePermissions(db)
    return permissions.check_update_permission(image_id, current_user)


def require_regeneration_permission(
    parent_image_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> PoetryImage:
    """
    依赖注入：要求图像再生成权限
    
    Args:
        parent_image_id: 父图像ID
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        父图像对象
        
    Raises:
        HTTPException: 如果无权再生成
    """
    permissions = PoetryImagePermissions(db)
    return permissions.check_regeneration_permission(parent_image_id, current_user)


def get_user_images_query(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    依赖注入：获取用户可访问的图像查询
    
    Args:
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        SQLAlchemy查询对象
    """
    permissions = PoetryImagePermissions(db)
    return permissions.get_user_accessible_images_query(current_user)