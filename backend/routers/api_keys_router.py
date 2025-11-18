"""
API密钥管理路由
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID
import logging

from database import get_db
from models import User, APIKey, ServiceProvider, FunctionType
from schemas import APIKeyCreate, APIKeyResponse
from auth import get_current_user
from encryption_service import encryption_service, mask_api_key

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("", response_model=APIKeyResponse, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    key_data: APIKeyCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    添加API密钥
    
    支持多服务商和功能类型的API密钥配置
    """
    try:
        # 验证服务商和功能类型
        # 将输入转换为大写以匹配枚举名称
        try:
            provider_name = key_data.provider.upper()
            provider = ServiceProvider[provider_name]
        except (KeyError, AttributeError):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"不支持的服务提供商: {key_data.provider}。支持的提供商: {[p.name for p in ServiceProvider]}"
            )
        
        try:
            function_type_name = key_data.function_type.upper()
            function_type = FunctionType[function_type_name]
        except (KeyError, AttributeError):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"不支持的功能类型: {key_data.function_type}。支持的类型: {[f.name for f in FunctionType]}"
            )
        
        # 加密API密钥
        encrypted_key = encryption_service.encrypt(key_data.api_key)
        
        # 创建API密钥记录
        db_key = APIKey(
            user_id=current_user.id,
            provider=provider,
            function_type=function_type,
            encrypted_key=encrypted_key,
            name=key_data.name,
            is_active=False  # 默认不激活
        )
        
        db.add(db_key)
        db.commit()
        db.refresh(db_key)
        
        logger.info(f"User {current_user.id} created API key for {provider.value}/{function_type.value}")
        
        # 返回响应（脱敏）
        return APIKeyResponse(
            id=db_key.id,
            provider=db_key.provider.value,
            function_type=db_key.function_type.value,
            masked_key=mask_api_key(key_data.api_key),
            name=db_key.name,
            is_active=db_key.is_active,
            created_at=db_key.created_at
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create API key: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建API密钥失败: {str(e)}"
        )


@router.get("")
async def list_api_keys(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    查看API密钥列表
    
    返回当前用户的所有API密钥（脱敏显示）
    """
    try:
        # 查询用户的所有API密钥
        keys = db.query(APIKey).filter(
            APIKey.user_id == current_user.id
        ).order_by(APIKey.created_at.desc()).all()
        
        # 构建响应列表
        response_keys = []
        for key in keys:
            # 解密密钥用于脱敏显示
            try:
                decrypted_key = encryption_service.decrypt(key.encrypted_key)
                masked_key = mask_api_key(decrypted_key)
            except Exception as e:
                logger.error(f"Failed to decrypt key {key.id}: {e}")
                masked_key = "***"
            
            response_keys.append(APIKeyResponse(
                id=key.id,
                provider=key.provider.value,
                function_type=key.function_type.value,
                masked_key=masked_key,
                name=key.name,
                is_active=key.is_active,
                created_at=key.created_at
            ))
        
        return {"keys": response_keys}
    
    except Exception as e:
        logger.error(f"Failed to list API keys: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"查询API密钥列表失败: {str(e)}"
        )


@router.put("/{key_id}/activate", response_model=APIKeyResponse)
async def activate_api_key(
    key_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    激活API密钥
    
    激活指定的API密钥，同时停用同一功能类型的其他密钥
    """
    try:
        # 查询密钥
        api_key = db.query(APIKey).filter(
            APIKey.id == key_id,
            APIKey.user_id == current_user.id
        ).first()
        
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="API密钥不存在或无权访问"
            )
        
        # 停用同一功能类型的其他密钥
        db.query(APIKey).filter(
            APIKey.user_id == current_user.id,
            APIKey.function_type == api_key.function_type,
            APIKey.id != key_id
        ).update({"is_active": False})
        
        # 激活当前密钥
        api_key.is_active = True
        
        db.commit()
        db.refresh(api_key)
        
        logger.info(f"User {current_user.id} activated API key {key_id}")
        
        # 解密密钥用于脱敏显示
        try:
            decrypted_key = encryption_service.decrypt(api_key.encrypted_key)
            masked_key = mask_api_key(decrypted_key)
        except Exception as e:
            logger.error(f"Failed to decrypt key {key_id}: {e}")
            masked_key = "***"
        
        return APIKeyResponse(
            id=api_key.id,
            provider=api_key.provider.value,
            function_type=api_key.function_type.value,
            masked_key=masked_key,
            name=api_key.name,
            is_active=api_key.is_active,
            created_at=api_key.created_at
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to activate API key: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"激活API密钥失败: {str(e)}"
        )


@router.put("/{key_id}/deactivate", response_model=APIKeyResponse)
async def deactivate_api_key(
    key_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    停用API密钥
    
    停用指定的API密钥
    """
    try:
        # 查询密钥
        api_key = db.query(APIKey).filter(
            APIKey.id == key_id,
            APIKey.user_id == current_user.id
        ).first()
        
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="API密钥不存在或无权访问"
            )
        
        # 停用密钥
        api_key.is_active = False
        
        db.commit()
        db.refresh(api_key)
        
        logger.info(f"User {current_user.id} deactivated API key {key_id}")
        
        # 解密密钥用于脱敏显示
        try:
            decrypted_key = encryption_service.decrypt(api_key.encrypted_key)
            masked_key = mask_api_key(decrypted_key)
        except Exception as e:
            logger.error(f"Failed to decrypt key {key_id}: {e}")
            masked_key = "***"
        
        return APIKeyResponse(
            id=api_key.id,
            provider=api_key.provider.value,
            function_type=api_key.function_type.value,
            masked_key=masked_key,
            name=api_key.name,
            is_active=api_key.is_active,
            created_at=api_key.created_at
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to deactivate API key: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"停用API密钥失败: {str(e)}"
        )


@router.delete("/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_api_key(
    key_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    删除API密钥
    
    从数据库中删除指定的API密钥
    """
    try:
        # 查询密钥
        api_key = db.query(APIKey).filter(
            APIKey.id == key_id,
            APIKey.user_id == current_user.id
        ).first()
        
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="API密钥不存在或无权访问"
            )
        
        # 删除密钥
        db.delete(api_key)
        db.commit()
        
        logger.info(f"User {current_user.id} deleted API key {key_id}")
        
        return None
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete API key: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除API密钥失败: {str(e)}"
        )


@router.get("/{key_id}", response_model=APIKeyResponse)
async def get_api_key(
    key_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    查看单个API密钥详情
    
    返回指定API密钥的详细信息（脱敏显示）
    """
    try:
        # 查询密钥
        api_key = db.query(APIKey).filter(
            APIKey.id == key_id,
            APIKey.user_id == current_user.id
        ).first()
        
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="API密钥不存在或无权访问"
            )
        
        # 解密密钥用于脱敏显示
        try:
            decrypted_key = encryption_service.decrypt(api_key.encrypted_key)
            masked_key = mask_api_key(decrypted_key)
        except Exception as e:
            logger.error(f"Failed to decrypt key {key_id}: {e}")
            masked_key = "***"
        
        return APIKeyResponse(
            id=api_key.id,
            provider=api_key.provider.value,
            function_type=api_key.function_type.value,
            masked_key=masked_key,
            name=api_key.name,
            is_active=api_key.is_active,
            created_at=api_key.created_at
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get API key: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"查询API密钥失败: {str(e)}"
        )


@router.get("/check/status")
async def check_api_key_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    检查API密钥配置状态
    
    返回用户是否已配置各功能类型的API密钥
    """
    try:
        # 检查文本生成功能的密钥
        text_gen_key = db.query(APIKey).filter(
            APIKey.user_id == current_user.id,
            APIKey.function_type == FunctionType.TEXT_GENERATION,
            APIKey.is_active == True
        ).first()
        
        # 检查图像生成功能的密钥
        image_gen_key = db.query(APIKey).filter(
            APIKey.user_id == current_user.id,
            APIKey.function_type == FunctionType.IMAGE_GENERATION,
            APIKey.is_active == True
        ).first()
        
        return {
            "text_generation": {
                "configured": text_gen_key is not None,
                "provider": text_gen_key.provider.value if text_gen_key else None
            },
            "image_generation": {
                "configured": image_gen_key is not None,
                "provider": image_gen_key.provider.value if image_gen_key else None
            }
        }
    
    except Exception as e:
        logger.error(f"Failed to check API key status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"检查API密钥状态失败: {str(e)}"
        )
