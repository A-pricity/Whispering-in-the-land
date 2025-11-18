"""
加密服务单元测试
测试API密钥加密、解密和脱敏功能
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import base64

from encryption_service import EncryptionService, mask_api_key, mask_email


@pytest.mark.unit
@pytest.mark.security
class TestEncryptionService:
    """加密服务测试"""
    
    @pytest.fixture
    def encryption_service_instance(self):
        """创建加密服务实例"""
        # 使用测试密钥
        with patch('encryption_service.settings') as mock_settings:
            # 生成一个有效的Fernet密钥
            from cryptography.fernet import Fernet
            test_key = Fernet.generate_key().decode()
            mock_settings.ENCRYPTION_KEY = test_key
            
            service = EncryptionService()
            return service
    
    def test_encrypt_decrypt_basic(self, encryption_service_instance):
        """测试基本加密解密"""
        plaintext = "sk-1234567890abcdef"
        
        # 加密
        encrypted = encryption_service_instance.encrypt(plaintext)
        
        # 验证加密结果
        assert encrypted != plaintext
        assert isinstance(encrypted, str)
        assert len(encrypted) > 0
        
        # 解密
        decrypted = encryption_service_instance.decrypt(encrypted)
        
        # 验证解密结果
        assert decrypted == plaintext
    
    def test_encrypt_different_keys(self, encryption_service_instance):
        """测试相同明文加密后结果不同"""
        plaintext = "test_api_key"
        
        # 多次加密相同内容
        encrypted1 = encryption_service_instance.encrypt(plaintext)
        encrypted2 = encryption_service_instance.encrypt(plaintext)
        
        # 加密结果应该不同（Fernet使用随机IV）
        assert encrypted1 != encrypted2
        
        # 但都能正确解密
        assert encryption_service_instance.decrypt(encrypted1) == plaintext
        assert encryption_service_instance.decrypt(encrypted2) == plaintext
    
    def test_encrypt_empty_string(self, encryption_service_instance):
        """测试加密空字符串"""
        plaintext = ""
        
        encrypted = encryption_service_instance.encrypt(plaintext)
        decrypted = encryption_service_instance.decrypt(encrypted)
        
        assert decrypted == plaintext
    
    def test_encrypt_unicode_characters(self, encryption_service_instance):
        """测试加密Unicode字符"""
        plaintext = "测试密钥🔑"
        
        encrypted = encryption_service_instance.encrypt(plaintext)
        decrypted = encryption_service_instance.decrypt(encrypted)
        
        assert decrypted == plaintext
    
    def test_encrypt_long_text(self, encryption_service_instance):
        """测试加密长文本"""
        plaintext = "a" * 1000
        
        encrypted = encryption_service_instance.encrypt(plaintext)
        decrypted = encryption_service_instance.decrypt(encrypted)
        
        assert decrypted == plaintext
        assert len(decrypted) == 1000
    
    def test_decrypt_invalid_ciphertext(self, encryption_service_instance):
        """测试解密无效密文"""
        invalid_ciphertext = "invalid_base64_string"
        
        with pytest.raises(ValueError, match="Failed to decrypt"):
            encryption_service_instance.decrypt(invalid_ciphertext)
    
    def test_decrypt_corrupted_ciphertext(self, encryption_service_instance):
        """测试解密损坏的密文"""
        plaintext = "test_key"
        encrypted = encryption_service_instance.encrypt(plaintext)
        
        # 损坏密文
        corrupted = encrypted[:-5] + "XXXXX"
        
        with pytest.raises(ValueError, match="Failed to decrypt"):
            encryption_service_instance.decrypt(corrupted)
    
    def test_encrypt_special_characters(self, encryption_service_instance):
        """测试加密特殊字符"""
        special_chars = "!@#$%^&*()_+-=[]{}|;:',.<>?/~`"
        
        encrypted = encryption_service_instance.encrypt(special_chars)
        decrypted = encryption_service_instance.decrypt(encrypted)
        
        assert decrypted == special_chars
    
    def test_multiple_encrypt_decrypt_cycles(self, encryption_service_instance):
        """测试多次加密解密循环"""
        original = "api_key_test"
        
        # 进行多次加密解密循环
        current = original
        for _ in range(10):
            encrypted = encryption_service_instance.encrypt(current)
            current = encryption_service_instance.decrypt(encrypted)
        
        # 最终结果应该与原始值相同
        assert current == original


@pytest.mark.unit
@pytest.mark.security
class TestMaskAPIKey:
    """API密钥脱敏测试"""
    
    def test_mask_normal_key(self):
        """测试脱敏正常长度的密钥"""
        api_key = "sk-1234567890abcdef"
        masked = mask_api_key(api_key)
        
        assert masked == "sk-1***cdef"
        assert "1234567890ab" not in masked
    
    def test_mask_short_key(self):
        """测试脱敏短密钥"""
        short_key = "short"
        masked = mask_api_key(short_key)
        
        assert masked == "***"
    
    def test_mask_exactly_8_chars(self):
        """测试脱敏恰好8个字符的密钥"""
        key = "12345678"
        masked = mask_api_key(key)
        
        assert masked == "***"
    
    def test_mask_9_chars(self):
        """测试脱敏9个字符的密钥"""
        key = "123456789"
        masked = mask_api_key(key)
        
        assert masked == "1234***6789"
        assert masked.startswith("1234")
        assert masked.endswith("6789")
    
    def test_mask_long_key(self):
        """测试脱敏长密钥"""
        long_key = "sk-proj-1234567890abcdefghijklmnopqrstuvwxyz"
        masked = mask_api_key(long_key)
        
        assert masked.startswith("sk-p")
        assert masked.endswith("wxyz")
        assert "***" in masked
        assert len(masked) == 11  # 4 + 3 + 4
    
    def test_mask_empty_key(self):
        """测试脱敏空密钥"""
        empty_key = ""
        masked = mask_api_key(empty_key)
        
        assert masked == "***"
    
    def test_mask_none_key(self):
        """测试脱敏None值"""
        masked = mask_api_key(None)
        
        assert masked == "***"
    
    def test_mask_preserves_prefix(self):
        """测试脱敏保留前缀"""
        keys = [
            "sk-1234567890abcdef",
            "zhipu-1234567890abcdef",
            "ms-1234567890abcdef"
        ]
        
        for key in keys:
            masked = mask_api_key(key)
            # 验证前4个字符被保留
            assert masked.startswith(key[:4])
            # 验证后4个字符被保留
            assert masked.endswith(key[-4:])


@pytest.mark.unit
@pytest.mark.security
class TestMaskEmail:
    """邮箱脱敏测试"""
    
    def test_mask_normal_email(self):
        """测试脱敏正常邮箱"""
        email = "user@example.com"
        masked = mask_email(email)
        
        assert masked == "us***r@example.com"
        assert "@example.com" in masked
        assert "user" not in masked
    
    def test_mask_short_local_part(self):
        """测试脱敏短本地部分的邮箱"""
        email = "ab@test.com"
        masked = mask_email(email)
        
        assert masked == "a***@test.com"
        assert "@test.com" in masked
    
    def test_mask_very_short_local_part(self):
        """测试脱敏非常短的本地部分"""
        email = "a@test.com"
        masked = mask_email(email)
        
        assert masked == "a***@test.com"
    
    def test_mask_long_email(self):
        """测试脱敏长邮箱"""
        email = "verylongemailaddress@example.com"
        masked = mask_email(email)
        
        assert masked.startswith("ve")
        assert masked.endswith("s@example.com")
        assert "***" in masked
    
    def test_mask_email_with_dots(self):
        """测试脱敏包含点的邮箱"""
        email = "first.last@example.com"
        masked = mask_email(email)
        
        assert "@example.com" in masked
        assert "***" in masked
        # 验证前2个字符和最后1个字符
        assert masked.startswith("fi")
        assert "t@example.com" in masked
    
    def test_mask_email_with_numbers(self):
        """测试脱敏包含数字的邮箱"""
        email = "user123@example.com"
        masked = mask_email(email)
        
        assert masked == "us***3@example.com"
    
    def test_mask_empty_email(self):
        """测试脱敏空邮箱"""
        email = ""
        masked = mask_email(email)
        
        assert masked == "***"
    
    def test_mask_invalid_email(self):
        """测试脱敏无效邮箱（无@符号）"""
        email = "notanemail"
        masked = mask_email(email)
        
        assert masked == "***"
    
    def test_mask_none_email(self):
        """测试脱敏None值"""
        masked = mask_email(None)
        
        assert masked == "***"
    
    def test_mask_preserves_domain(self):
        """测试脱敏保留域名"""
        emails = [
            "user@gmail.com",
            "admin@company.org",
            "test@subdomain.example.com"
        ]
        
        for email in emails:
            masked = mask_email(email)
            domain = email.split('@')[1]
            # 验证域名被完整保留
            assert f"@{domain}" in masked


@pytest.mark.unit
@pytest.mark.security
class TestEncryptionServiceInitialization:
    """加密服务初始化测试"""
    
    def test_init_with_valid_key(self):
        """测试使用有效密钥初始化"""
        from cryptography.fernet import Fernet
        
        with patch('encryption_service.settings') as mock_settings:
            valid_key = Fernet.generate_key().decode()
            mock_settings.ENCRYPTION_KEY = valid_key
            
            service = EncryptionService()
            assert service.cipher is not None
    
    def test_init_with_missing_key(self):
        """测试缺少密钥时初始化失败"""
        with patch('encryption_service.settings') as mock_settings:
            mock_settings.ENCRYPTION_KEY = None
            
            with pytest.raises(ValueError, match="ENCRYPTION_KEY not set"):
                EncryptionService()
    
    def test_init_with_invalid_key_format(self):
        """测试使用无效格式密钥初始化"""
        with patch('encryption_service.settings') as mock_settings:
            # 无效的密钥格式
            mock_settings.ENCRYPTION_KEY = "invalid_key_format"
            
            # 应该生成警告并创建新密钥
            with patch('encryption_service.logger') as mock_logger:
                service = EncryptionService()
                # 验证警告被记录
                assert mock_logger.warning.called


@pytest.mark.unit
@pytest.mark.security
class TestEncryptionEdgeCases:
    """加密服务边界情况测试"""
    
    @pytest.fixture
    def service(self):
        """创建加密服务实例"""
        from cryptography.fernet import Fernet
        
        with patch('encryption_service.settings') as mock_settings:
            test_key = Fernet.generate_key().decode()
            mock_settings.ENCRYPTION_KEY = test_key
            return EncryptionService()
    
    def test_encrypt_whitespace(self, service):
        """测试加密空白字符"""
        whitespace = "   \t\n   "
        
        encrypted = service.encrypt(whitespace)
        decrypted = service.decrypt(encrypted)
        
        assert decrypted == whitespace
    
    def test_encrypt_newlines(self, service):
        """测试加密包含换行符的文本"""
        text_with_newlines = "line1\nline2\nline3"
        
        encrypted = service.encrypt(text_with_newlines)
        decrypted = service.decrypt(encrypted)
        
        assert decrypted == text_with_newlines
        assert decrypted.count('\n') == 2
    
    def test_encrypt_json_string(self, service):
        """测试加密JSON字符串"""
        import json
        
        json_data = json.dumps({
            "api_key": "sk-test123",
            "provider": "openai"
        })
        
        encrypted = service.encrypt(json_data)
        decrypted = service.decrypt(encrypted)
        
        assert decrypted == json_data
        # 验证可以解析回JSON
        parsed = json.loads(decrypted)
        assert parsed["api_key"] == "sk-test123"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
