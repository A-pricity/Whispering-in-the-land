"""
安全增强功能测试
测试速率限制、输入验证和文件安全检查
"""
import pytest
from security_validators import InputValidator, FileSecurityValidator
from encryption_service import mask_api_key, mask_email


@pytest.mark.unit
@pytest.mark.security
class TestInputValidator:
    """输入验证器测试"""
    
    def test_sql_injection_detection(self):
        """测试SQL注入检测"""
        # 安全输入
        assert InputValidator.check_sql_injection("normal_username") == True
        assert InputValidator.check_sql_injection("user123") == True
        
        # SQL注入尝试
        assert InputValidator.check_sql_injection("admin' OR '1'='1") == False
        assert InputValidator.check_sql_injection("user; DROP TABLE users;") == False
        assert InputValidator.check_sql_injection("1' UNION SELECT * FROM users--") == False
    
    def test_xss_detection(self):
        """测试XSS攻击检测"""
        # 安全输入
        assert InputValidator.check_xss("Hello World") == True
        assert InputValidator.check_xss("用户名123") == True
        
        # XSS尝试
        assert InputValidator.check_xss("<script>alert('xss')</script>") == False
        assert InputValidator.check_xss("javascript:alert(1)") == False
        assert InputValidator.check_xss("<img src=x onerror=alert(1)>") == False
    
    def test_path_traversal_detection(self):
        """测试路径遍历检测"""
        # 安全输入
        assert InputValidator.check_path_traversal("normal_file.txt") == True
        assert InputValidator.check_path_traversal("folder/file.txt") == True
        
        # 路径遍历尝试
        assert InputValidator.check_path_traversal("../../../etc/passwd") == False
        assert InputValidator.check_path_traversal("..\\..\\windows\\system32") == False
        assert InputValidator.check_path_traversal("%2e%2e/file") == False
    
    def test_sanitize_string(self):
        """测试字符串清理"""
        # 移除控制字符
        result = InputValidator.sanitize_string("hello\x00world\x1f")
        assert result == "helloworld"
        
        # 长度限制
        result = InputValidator.sanitize_string("a" * 100, max_length=50)
        assert len(result) == 50
        
        # 去除首尾空格
        result = InputValidator.sanitize_string("  hello  ")
        assert result == "hello"


@pytest.mark.unit
@pytest.mark.security
class TestFileSecurityValidator:
    """文件安全验证器测试"""
    
    def test_validate_file_extension(self):
        """测试文件扩展名验证"""
        # 允许的扩展名
        is_valid, _ = FileSecurityValidator.validate_file_extension("document.docx")
        assert is_valid == True
        
        is_valid, _ = FileSecurityValidator.validate_file_extension("file.pdf")
        assert is_valid == True
        
        # 危险的扩展名
        is_valid, msg = FileSecurityValidator.validate_file_extension("malware.exe")
        assert is_valid == False
        assert "不允许" in msg
        
        is_valid, msg = FileSecurityValidator.validate_file_extension("script.bat")
        assert is_valid == False
        
        # 不支持的扩展名
        is_valid, msg = FileSecurityValidator.validate_file_extension("file.xyz")
        assert is_valid == False
        assert "不支持" in msg
    
    def test_validate_file_size(self):
        """测试文件大小验证"""
        # 正常大小
        is_valid, _ = FileSecurityValidator.validate_file_size(1024 * 1024)  # 1MB
        assert is_valid == True
        
        # 空文件
        is_valid, msg = FileSecurityValidator.validate_file_size(0)
        assert is_valid == False
        assert "不能为空" in msg
        
        # 超大文件
        is_valid, msg = FileSecurityValidator.validate_file_size(100 * 1024 * 1024)  # 100MB
        assert is_valid == False
        assert "超过限制" in msg
    
    def test_sanitize_filename(self):
        """测试文件名清理"""
        # 移除危险字符
        result = FileSecurityValidator.sanitize_filename("file<>:name.txt")
        assert "<" not in result
        assert ">" not in result
        assert ":" not in result
        
        # 移除路径分隔符
        result = FileSecurityValidator.sanitize_filename("../../../file.txt")
        assert result == "file.txt"
        
        # 长度限制
        long_name = "a" * 300 + ".txt"
        result = FileSecurityValidator.sanitize_filename(long_name)
        assert len(result) <= 204  # 200 + ".txt"


@pytest.mark.unit
@pytest.mark.security
class TestDataMasking:
    """数据脱敏测试"""
    
    def test_mask_api_key(self):
        """测试API密钥脱敏"""
        # 正常密钥
        masked = mask_api_key("sk-1234567890abcdef")
        assert masked == "sk-1***cdef"
        assert "1234567890ab" not in masked
        
        # 短密钥
        masked = mask_api_key("short")
        assert masked == "***"
    
    def test_mask_email(self):
        """测试邮箱脱敏"""
        # 正常邮箱
        masked = mask_email("user@example.com")
        assert masked == "us***r@example.com"
        assert "user" not in masked
        
        # 短邮箱
        masked = mask_email("ab@test.com")
        assert masked == "a***@test.com"


@pytest.mark.unit
@pytest.mark.security
def test_rate_limits_configuration():
    """测试速率限制配置"""
    from rate_limits import RateLimits
    
    # 验证所有速率限制规则都已定义
    assert hasattr(RateLimits, 'AUTH_LOGIN')
    assert hasattr(RateLimits, 'AUTH_REGISTER')
    assert hasattr(RateLimits, 'AI_GENERATE_MATERIAL')
    assert hasattr(RateLimits, 'FILE_UPLOAD')
    
    # 验证规则格式正确
    assert "/" in RateLimits.AUTH_LOGIN
    assert "/" in RateLimits.AI_GENERATE_MATERIAL


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v"])
