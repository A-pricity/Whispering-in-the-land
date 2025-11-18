"""
认证路由
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
import logging
import os
import uuid
from PIL import Image
from pathlib import Path

from database import get_db
from models import User
from schemas import (
    UserRegister,
    UserLogin,
    UserLoginResponse,
    UserResponse,
    PasswordChange,
    UserUpdate,
    MessageResponse
)
from auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user
)
from rate_limits import limiter, RateLimits
from config import settings

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit(RateLimits.AUTH_REGISTER)
async def register_user(request: Request, user_data: UserRegister, db: Session = Depends(get_db)):
    """
    用户注册
    
    创建新用户账户并分配对应角色
    
    速率限制：每分钟最多5次注册请求
    
    - **username**: 用户名（3-50字符，仅字母数字下划线）
    - **email**: 邮箱地址
    - **password**: 密码（至少6字符）
    - **role**: 用户角色（teacher/student）
    """
    # 检查用户名是否已存在
    existing_user = db.query(User).filter(User.username == user_data.username).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名已存在"
        )
    
    # 检查邮箱是否已存在
    existing_email = db.query(User).filter(User.email == user_data.email).first()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="邮箱已被注册"
        )
    
    # 创建新用户
    try:
        new_user = User(
            username=user_data.username,
            email=user_data.email,
            password_hash=hash_password(user_data.password),
            role=user_data.role
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        logger.info(f"New user registered: {new_user.username} (ID: {new_user.id})")
        
        return new_user
        
    except IntegrityError as e:
        db.rollback()
        logger.error(f"Database integrity error during registration: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="注册失败，请检查输入信息"
        )


@router.post("/login", response_model=UserLoginResponse)
@limiter.limit(RateLimits.AUTH_LOGIN)
async def login_user(request: Request, credentials: UserLogin, db: Session = Depends(get_db)):
    """
    用户登录
    
    使用用户名和密码登录，返回JWT令牌
    
    速率限制：每分钟最多5次登录请求
    
    - **username**: 用户名
    - **password**: 密码
    """
    # 查找用户
    user = db.query(User).filter(User.username == credentials.username).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误"
        )
    
    # 验证密码
    if not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误"
        )
    
    # 生成JWT令牌
    access_token = create_access_token(
        data={"sub": str(user.id), "role": user.role.value}
    )
    
    logger.info(f"User logged in: {user.username} (ID: {user.id})")
    
    return UserLoginResponse(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.from_orm(user)
    )


@router.get("/me", response_model=UserResponse)
def get_current_user_info(current_user: User = Depends(get_current_user)):
    """
    获取当前用户信息
    
    返回当前认证用户的详细信息
    """
    return current_user


@router.put("/me", response_model=UserResponse)
def update_current_user(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    更新当前用户信息
    
    更新当前用户的个人信息
    
    - **email**: 新邮箱（可选）
    - **avatar_url**: 头像URL（可选）
    """
    # 如果更新邮箱，检查是否已被使用
    if user_update.email and user_update.email != current_user.email:
        existing_email = db.query(User).filter(
            User.email == user_update.email,
            User.id != current_user.id
        ).first()
        
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="邮箱已被使用"
            )
        
        current_user.email = user_update.email
    
    # 更新头像
    if user_update.avatar_url is not None:
        current_user.avatar_url = user_update.avatar_url
    
    try:
        db.commit()
        db.refresh(current_user)
        
        logger.info(f"User updated profile: {current_user.username} (ID: {current_user.id})")
        
        return current_user
        
    except IntegrityError as e:
        db.rollback()
        logger.error(f"Database integrity error during profile update: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="更新失败，请检查输入信息"
        )


@router.post("/change-password", response_model=MessageResponse)
@limiter.limit(RateLimits.AUTH_PASSWORD_CHANGE)
async def change_password(
    request: Request,
    password_data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    修改密码
    
    修改当前用户的密码
    
    速率限制：每分钟最多3次
    
    - **old_password**: 旧密码
    - **new_password**: 新密码（至少6字符）
    """
    # 验证旧密码
    if not verify_password(password_data.old_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="旧密码错误"
        )
    
    # 更新密码
    current_user.password_hash = hash_password(password_data.new_password)
    
    try:
        db.commit()
        
        logger.info(f"User changed password: {current_user.username} (ID: {current_user.id})")
        
        return MessageResponse(message="密码修改成功")
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error changing password: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="密码修改失败"
        )


@router.post("/avatar", response_model=dict)
@limiter.limit(RateLimits.AUTH_PASSWORD_CHANGE)
async def upload_avatar(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    上传用户头像
    
    上传并处理用户头像图片，自动调整大小为200x200像素
    
    速率限制：每分钟最多3次
    
    - **file**: 图片文件（JPEG、PNG、GIF格式，最大5MB）
    
    返回：
    - **avatar_url**: 头像访问URL
    """
    # 验证文件格式
    allowed_formats = ['image/jpeg', 'image/png', 'image/gif']
    if file.content_type not in allowed_formats:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不支持的文件格式，仅支持JPEG、PNG、GIF格式"
        )
    
    # 读取文件内容
    contents = await file.read()
    
    # 验证文件大小（最大5MB）
    max_size = 5 * 1024 * 1024  # 5MB
    if len(contents) > max_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="文件过大，最大允许5MB"
        )
    
    try:
        # 使用Pillow打开图片
        from io import BytesIO
        image = Image.open(BytesIO(contents))
        
        # 转换为RGB模式（处理RGBA和其他模式）
        if image.mode in ('RGBA', 'LA', 'P'):
            # 创建白色背景
            background = Image.new('RGB', image.size, (255, 255, 255))
            if image.mode == 'P':
                image = image.convert('RGBA')
            background.paste(image, mask=image.split()[-1] if image.mode in ('RGBA', 'LA') else None)
            image = background
        elif image.mode != 'RGB':
            image = image.convert('RGB')
        
        # 调整大小为200x200，保持纵横比并居中裁剪
        target_size = (200, 200)
        
        # 计算裁剪区域（中心裁剪）
        width, height = image.size
        aspect_ratio = width / height
        target_aspect_ratio = 1.0  # 正方形
        
        if aspect_ratio > target_aspect_ratio:
            # 图片更宽，裁剪左右
            new_width = int(height * target_aspect_ratio)
            left = (width - new_width) // 2
            image = image.crop((left, 0, left + new_width, height))
        elif aspect_ratio < target_aspect_ratio:
            # 图片更高，裁剪上下
            new_height = int(width / target_aspect_ratio)
            top = (height - new_height) // 2
            image = image.crop((0, top, width, top + new_height))
        
        # 调整到目标大小
        image = image.resize(target_size, Image.Resampling.LANCZOS)
        
        # 生成唯一文件名
        file_extension = '.jpg'  # 统一保存为JPEG格式
        filename = f"{uuid.uuid4()}{file_extension}"
        
        # 确保avatars目录存在
        avatar_dir = Path(settings.UPLOAD_DIR) / "avatars"
        avatar_dir.mkdir(parents=True, exist_ok=True)
        
        # 保存文件
        file_path = avatar_dir / filename
        image.save(file_path, 'JPEG', quality=85, optimize=True)
        
        # 删除旧头像文件（如果存在）
        if current_user.avatar_url:
            old_filename = current_user.avatar_url.split('/')[-1]
            old_file_path = avatar_dir / old_filename
            if old_file_path.exists():
                try:
                    old_file_path.unlink()
                except Exception as e:
                    logger.warning(f"Failed to delete old avatar: {e}")
        
        # 更新用户头像URL
        avatar_url = f"/uploads/avatars/{filename}"
        current_user.avatar_url = avatar_url
        
        db.commit()
        db.refresh(current_user)
        
        logger.info(f"User uploaded avatar: {current_user.username} (ID: {current_user.id})")
        
        return {
            "avatar_url": avatar_url,
            "message": "头像上传成功"
        }
        
    except Exception as e:
        logger.error(f"Error processing avatar upload: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"头像处理失败: {str(e)}"
        )


@router.delete("/avatar", response_model=MessageResponse)
@limiter.limit(RateLimits.AUTH_PASSWORD_CHANGE)
async def delete_avatar(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    删除用户头像
    
    删除当前用户的头像并恢复为默认状态
    
    速率限制：每分钟最多3次
    """
    if not current_user.avatar_url:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户没有设置头像"
        )
    
    try:
        # 删除头像文件
        filename = current_user.avatar_url.split('/')[-1]
        avatar_dir = Path(settings.UPLOAD_DIR) / "avatars"
        file_path = avatar_dir / filename
        
        if file_path.exists():
            file_path.unlink()
            logger.info(f"Deleted avatar file: {file_path}")
        
        # 更新数据库
        current_user.avatar_url = None
        db.commit()
        
        logger.info(f"User deleted avatar: {current_user.username} (ID: {current_user.id})")
        
        return MessageResponse(message="头像删除成功")
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting avatar: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"头像删除失败: {str(e)}"
        )
