"""
安全验证模块
提供输入验证、文件安全检查等功能
"""
import re
import os
from typing import Tuple, Optional
from fastapi import UploadFile, HTTPException, status
import logging

# python-magic是可选依赖，用于文件内容验证
try:
    import magic
    HAS_MAGIC = True
except ImportError:
    HAS_MAGIC = False
    logging.warning("python-magic not installed, file content validation disabled")

logger = logging.getLogger(__name__)


class InputValidator:
    """输入验证器"""
    
    # SQL注入关键字黑名单
    SQL_INJECTION_PATTERNS = [
        r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|EXECUTE|UNION|DECLARE)\b)",
        r"(--|;|\/\*|\*\/|xp_|sp_)",
        r"(\bOR\b.*=.*|AND\b.*=.*)",
        r"('|\"|`)(.*)(SELECT|INSERT|UPDATE|DELETE|DROP)",
    ]
    
    # XSS攻击模式
    XSS_PATTERNS = [
        r"<script[^>]*>.*?</script>",
        r"javascript:",
        r"on\w+\s*=",
        r"<iframe",
        r"<object",
        r"<embed",
    ]
    
    # 路径遍历模式
    PATH_TRAVERSAL_PATTERNS = [
        r"\.\./",
        r"\.\.",
        r"%2e%2e",
        r"\.\.\\",
    ]
    
    @classmethod
    def check_sql_injection(cls, value: str) -> bool:
        """
        检查SQL注入攻击
        
        Args:
            value: 要检查的字符串
            
        Returns:
            True if safe, False if potential SQL injection detected
        """
        if not value:
            return True
        
        value_upper = value.upper()
        
        for pattern in cls.SQL_INJECTION_PATTERNS:
            if re.search(pattern, value_upper, re.IGNORECASE):
                logger.warning(f"Potential SQL injection detected: {value[:50]}")
                return False
        
        return True
    
    @classmethod
    def check_xss(cls, value: str) -> bool:
        """
        检查XSS攻击
        
        Args:
            value: 要检查的字符串
            
        Returns:
            True if safe, False if potential XSS detected
        """
        if not value:
            return True
        
        for pattern in cls.XSS_PATTERNS:
            if re.search(pattern, value, re.IGNORECASE):
                logger.warning(f"Potential XSS detected: {value[:50]}")
                return False
        
        return True
    
    @classmethod
    def check_path_traversal(cls, value: str) -> bool:
        """
        检查路径遍历攻击
        
        Args:
            value: 要检查的字符串
            
        Returns:
            True if safe, False if potential path traversal detected
        """
        if not value:
            return True
        
        for pattern in cls.PATH_TRAVERSAL_PATTERNS:
            if re.search(pattern, value, re.IGNORECASE):
                logger.warning(f"Potential path traversal detected: {value[:50]}")
                return False
        
        return True
    
    @classmethod
    def sanitize_string(cls, value: str, max_length: Optional[int] = None) -> str:
        """
        清理字符串，移除潜在危险字符
        
        Args:
            value: 要清理的字符串
            max_length: 最大长度限制
            
        Returns:
            清理后的字符串
        """
        if not value:
            return value
        
        # 移除控制字符
        sanitized = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', value)
        
        # 限制长度
        if max_length and len(sanitized) > max_length:
            sanitized = sanitized[:max_length]
        
        return sanitized.strip()
    
    @classmethod
    def validate_safe_input(cls, value: str, field_name: str = "input") -> str:
        """
        综合验证输入安全性
        
        Args:
            value: 要验证的字符串
            field_name: 字段名称（用于错误消息）
            
        Returns:
            验证通过的字符串
            
        Raises:
            HTTPException: 如果检测到安全威胁
        """
        if not value:
            return value
        
        if not cls.check_sql_injection(value):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{field_name}包含非法字符"
            )
        
        if not cls.check_xss(value):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{field_name}包含非法字符"
            )
        
        if not cls.check_path_traversal(value):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{field_name}包含非法字符"
            )
        
        return value


class FileSecurityValidator:
    """文件安全验证器"""
    
    # 允许的文件扩展名和对应的MIME类型
    ALLOWED_FILE_TYPES = {
        # 文档类型
        '.docx': ['application/vnd.openxmlformats-officedocument.wordprocessingml.document'],
        '.pdf': ['application/pdf'],
        '.md': ['text/markdown', 'text/plain'],
        '.txt': ['text/plain'],
        
        # 图片类型
        '.jpg': ['image/jpeg'],
        '.jpeg': ['image/jpeg'],
        '.png': ['image/png'],
        '.gif': ['image/gif'],
        '.webp': ['image/webp'],
    }
    
    # 危险的文件扩展名
    DANGEROUS_EXTENSIONS = [
        '.exe', '.bat', '.cmd', '.com', '.pif', '.scr',
        '.vbs', '.js', '.jar', '.msi', '.dll', '.so',
        '.sh', '.php', '.asp', '.aspx', '.jsp'
    ]
    
    # 最大文件大小（字节）
    MAX_FILE_SIZES = {
        'document': 50 * 1024 * 1024,  # 50MB for documents
        'image': 10 * 1024 * 1024,      # 10MB for images
        'default': 50 * 1024 * 1024     # 50MB default
    }
    
    @classmethod
    def validate_file_extension(cls, filename: str) -> Tuple[bool, str]:
        """
        验证文件扩展名
        
        Args:
            filename: 文件名
            
        Returns:
            (is_valid, error_message)
        """
        if not filename:
            return False, "文件名不能为空"
        
        # 获取文件扩展名
        file_ext = os.path.splitext(filename)[1].lower()
        
        # 检查是否为危险扩展名
        if file_ext in cls.DANGEROUS_EXTENSIONS:
            logger.warning(f"Dangerous file extension detected: {file_ext}")
            return False, f"不允许上传{file_ext}类型的文件"
        
        # 检查是否在允许列表中
        if file_ext not in cls.ALLOWED_FILE_TYPES:
            return False, f"不支持的文件格式。支持的格式: {', '.join(cls.ALLOWED_FILE_TYPES.keys())}"
        
        return True, ""
    
    @classmethod
    def validate_file_size(cls, file_size: int, file_type: str = 'default') -> Tuple[bool, str]:
        """
        验证文件大小
        
        Args:
            file_size: 文件大小（字节）
            file_type: 文件类型（document/image/default）
            
        Returns:
            (is_valid, error_message)
        """
        max_size = cls.MAX_FILE_SIZES.get(file_type, cls.MAX_FILE_SIZES['default'])
        
        if file_size > max_size:
            max_size_mb = max_size / 1024 / 1024
            return False, f"文件大小超过限制（最大{max_size_mb:.0f}MB）"
        
        if file_size == 0:
            return False, "文件不能为空"
        
        return True, ""
    
    @classmethod
    def validate_mime_type(cls, filename: str, content_type: str) -> Tuple[bool, str]:
        """
        验证MIME类型
        
        Args:
            filename: 文件名
            content_type: Content-Type头
            
        Returns:
            (is_valid, error_message)
        """
        file_ext = os.path.splitext(filename)[1].lower()
        
        if file_ext not in cls.ALLOWED_FILE_TYPES:
            return False, "不支持的文件格式"
        
        allowed_mimes = cls.ALLOWED_FILE_TYPES[file_ext]
        
        if content_type and content_type not in allowed_mimes:
            logger.warning(
                f"MIME type mismatch: file={filename}, "
                f"expected={allowed_mimes}, got={content_type}"
            )
            # 不直接拒绝，因为客户端可能发送错误的MIME类型
            # 但记录警告日志
        
        return True, ""
    
    @classmethod
    def validate_file_content(cls, file_path: str, expected_ext: str) -> Tuple[bool, str]:
        """
        验证文件内容（使用python-magic检查真实文件类型）
        
        Args:
            file_path: 文件路径
            expected_ext: 期望的文件扩展名
            
        Returns:
            (is_valid, error_message)
        """
        if not HAS_MAGIC:
            logger.debug("python-magic not available, skipping content validation")
            return True, ""
        
        try:
            # 使用python-magic检查文件类型
            mime = magic.Magic(mime=True)
            actual_mime = mime.from_file(file_path)
            
            # 获取期望的MIME类型
            expected_mimes = cls.ALLOWED_FILE_TYPES.get(expected_ext, [])
            
            if actual_mime not in expected_mimes:
                logger.warning(
                    f"File content mismatch: expected={expected_mimes}, "
                    f"actual={actual_mime}, file={file_path}"
                )
                return False, "文件内容与扩展名不匹配"
            
            return True, ""
            
        except Exception as e:
            logger.error(f"Failed to validate file content: {e}")
            # 如果magic检查失败，不阻止上传，但记录日志
            return True, ""
    
    @classmethod
    async def validate_upload_file(
        cls,
        file: UploadFile,
        file_type: str = 'document',
        check_content: bool = False
    ) -> Tuple[bool, str]:
        """
        综合验证上传文件
        
        Args:
            file: 上传的文件对象
            file_type: 文件类型（document/image）
            check_content: 是否检查文件内容
            
        Returns:
            (is_valid, error_message)
        """
        # 验证文件名
        if not file.filename:
            return False, "文件名不能为空"
        
        # 验证扩展名
        is_valid, error_msg = cls.validate_file_extension(file.filename)
        if not is_valid:
            return False, error_msg
        
        # 验证MIME类型
        is_valid, error_msg = cls.validate_mime_type(file.filename, file.content_type)
        if not is_valid:
            return False, error_msg
        
        # 读取文件大小
        file.file.seek(0, 2)  # 移动到文件末尾
        file_size = file.file.tell()
        file.file.seek(0)  # 重置到文件开头
        
        # 验证文件大小
        is_valid, error_msg = cls.validate_file_size(file_size, file_type)
        if not is_valid:
            return False, error_msg
        
        return True, ""
    
    @classmethod
    def sanitize_filename(cls, filename: str) -> str:
        """
        清理文件名，移除危险字符
        
        Args:
            filename: 原始文件名
            
        Returns:
            清理后的文件名
        """
        # 移除路径分隔符和特殊字符
        sanitized = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '', filename)
        
        # 移除前导/尾随空格和点
        sanitized = sanitized.strip('. ')
        
        # 限制文件名长度
        name, ext = os.path.splitext(sanitized)
        if len(name) > 200:
            name = name[:200]
        
        return name + ext


class RequestBodyValidator:
    """请求体验证器"""
    
    # 最大请求体大小（字节）
    MAX_BODY_SIZE = 10 * 1024 * 1024  # 10MB
    
    @classmethod
    def validate_body_size(cls, content_length: Optional[int]) -> bool:
        """
        验证请求体大小
        
        Args:
            content_length: Content-Length头的值
            
        Returns:
            True if valid, False otherwise
        """
        if content_length is None:
            return True
        
        if content_length > cls.MAX_BODY_SIZE:
            logger.warning(f"Request body too large: {content_length} bytes")
            return False
        
        return True
