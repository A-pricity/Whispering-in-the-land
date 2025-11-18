"""
认证系统单元测试（不依赖数据库）
"""
import pytest
from datetime import timedelta
from uuid import uuid4

from auth import (
    hash_password,
    verify_password,
    create_access_token,
    verify_token
)
from models import UserRole


@pytest.mark.unit
@pytest.mark.auth
class TestPasswordHashing:
    """密码哈希测试"""
    
    def test_hash_password(self):
        """测试密码哈希"""
        password = "test_password_123"
        hashed = hash_password(password)
        
        # 哈希后的密码应该不同于原密码
        assert hashed != password
        # 哈希后的密码应该是字符串
        assert isinstance(hashed, str)
        # bcrypt哈希应该以$2b$开头
        assert hashed.startswith("$2b$")
    
    def test_verify_password_correct(self):
        """测试验证正确密码"""
        password = "correct_password"
        hashed = hash_password(password)
        
        # 验证正确密码应该返回True
        assert verify_password(password, hashed) is True
    
    def test_verify_password_incorrect(self):
        """测试验证错误密码"""
        password = "correct_password"
        wrong_password = "wrong_password"
        hashed = hash_password(password)
        
        # 验证错误密码应该返回False
        assert verify_password(wrong_password, hashed) is False
    
    def test_same_password_different_hashes(self):
        """测试相同密码生成不同哈希"""
        password = "same_password"
        hash1 = hash_password(password)
        hash2 = hash_password(password)
        
        # 相同密码应该生成不同的哈希（因为salt不同）
        assert hash1 != hash2
        # 但都应该能验证通过
        assert verify_password(password, hash1) is True
        assert verify_password(password, hash2) is True


@pytest.mark.unit
@pytest.mark.auth
class TestJWTToken:
    """JWT令牌测试"""
    
    def test_create_access_token(self):
        """测试创建访问令牌"""
        user_id = str(uuid4())
        data = {"sub": user_id, "role": "teacher"}
        
        token = create_access_token(data)
        
        # 令牌应该是字符串
        assert isinstance(token, str)
        # 令牌应该包含三个部分（header.payload.signature）
        assert len(token.split('.')) == 3
    
    def test_verify_token_valid(self):
        """测试验证有效令牌"""
        user_id = str(uuid4())
        data = {"sub": user_id, "role": "teacher"}
        
        token = create_access_token(data)
        payload = verify_token(token)
        
        # 验证payload包含正确的数据
        assert payload["sub"] == user_id
        assert payload["role"] == "teacher"
        assert "exp" in payload  # 应该包含过期时间
    
    def test_verify_token_expired(self):
        """测试验证过期令牌"""
        from jose import JWTError
        
        user_id = str(uuid4())
        data = {"sub": user_id, "role": "student"}
        
        # 创建已过期的令牌（-1秒）
        token = create_access_token(data, expires_delta=timedelta(seconds=-1))
        
        # 验证过期令牌应该抛出异常
        with pytest.raises(JWTError):
            verify_token(token)
    
    def test_verify_token_invalid(self):
        """测试验证无效令牌"""
        from jose import JWTError
        
        invalid_token = "invalid.token.string"
        
        # 验证无效令牌应该抛出异常
        with pytest.raises(JWTError):
            verify_token(invalid_token)
    
    def test_token_with_custom_expiration(self):
        """测试自定义过期时间的令牌"""
        user_id = str(uuid4())
        data = {"sub": user_id, "role": "admin"}
        
        # 创建1小时后过期的令牌
        token = create_access_token(data, expires_delta=timedelta(hours=1))
        payload = verify_token(token)
        
        # 验证令牌有效
        assert payload["sub"] == user_id
        assert payload["role"] == "admin"


@pytest.mark.unit
@pytest.mark.auth
class TestRoleValidation:
    """角色验证测试"""
    
    def test_user_role_enum(self):
        """测试用户角色枚举"""
        # 验证所有角色值
        assert UserRole.ADMIN.value == "admin"
        assert UserRole.TEACHER.value == "teacher"
        assert UserRole.STUDENT.value == "student"
    
    def test_role_comparison(self):
        """测试角色比较"""
        admin = UserRole.ADMIN
        teacher = UserRole.TEACHER
        student = UserRole.STUDENT
        
        # 角色应该可以比较
        assert admin == UserRole.ADMIN
        assert teacher != admin
        assert student != teacher


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
