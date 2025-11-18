"""
加密服务模块
用于API密钥的加密和解密
"""
from cryptography.fernet import Fernet
import base64
import os
import logging

from config import settings

logger = logging.getLogger(__name__)


class EncryptionService:
    """加密服务类"""
    
    def __init__(self):
        """初始化加密服务"""
        # 从环境变量获取加密密钥
        key = settings.ENCRYPTION_KEY
        if not key:
            raise ValueError("ENCRYPTION_KEY not set in configuration")
        
        # 确保密钥是有效的Fernet密钥格式
        try:
            # 如果密钥不是base64编码的，需要转换
            if len(key) != 44 or not key.endswith('='):
                # 生成一个有效的Fernet密钥
                logger.warning("Invalid ENCRYPTION_KEY format, generating a valid key")
                key = Fernet.generate_key().decode()
                logger.info(f"Generated new encryption key. Please update ENCRYPTION_KEY in .env to: {key}")
            
            self.cipher = Fernet(key.encode())
        except Exception as e:
            logger.error(f"Failed to initialize encryption service: {e}")
            raise ValueError(f"Invalid ENCRYPTION_KEY: {e}")
    
    def encrypt(self, plaintext: str) -> str:
        """
        加密明文
        
        Args:
            plaintext: 要加密的明文字符串
            
        Returns:
            加密后的base64编码字符串
        """
        try:
            encrypted = self.cipher.encrypt(plaintext.encode())
            return base64.b64encode(encrypted).decode()
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            raise ValueError(f"Failed to encrypt data: {e}")
    
    def decrypt(self, ciphertext: str) -> str:
        """
        解密密文
        
        Args:
            ciphertext: 要解密的base64编码字符串
            
        Returns:
            解密后的明文字符串
        """
        try:
            encrypted = base64.b64decode(ciphertext.encode())
            decrypted = self.cipher.decrypt(encrypted)
            return decrypted.decode()
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            raise ValueError(f"Failed to decrypt data: {e}")


# 创建全局加密服务实例
encryption_service = EncryptionService()


def mask_api_key(api_key: str) -> str:
    """
    API密钥脱敏显示
    
    Args:
        api_key: 完整的API密钥
        
    Returns:
        脱敏后的密钥字符串
    """
    if not api_key:
        return "***"
    
    if len(api_key) <= 8:
        return "***"
    
    return f"{api_key[:4]}***{api_key[-4:]}"


def mask_email(email: str) -> str:
    """
    邮箱脱敏
    
    Args:
        email: 完整的邮箱地址
        
    Returns:
        脱敏后的邮箱地址
    """
    if not email or '@' not in email:
        return "***"
    
    local, domain = email.split('@')
    if len(local) <= 3:
        masked_local = local[0] + '***'
    else:
        masked_local = local[:2] + '***' + local[-1]
    
    return f"{masked_local}@{domain}"
