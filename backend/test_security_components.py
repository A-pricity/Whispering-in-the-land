"""
安全组件基础测试
验证API密钥验证、权限控制、内容审核和速率限制的基本功能
"""
import pytest
from unittest.mock import Mock, MagicMock
from uuid import uuid4
from datetime import datetime

from models import User, UserRole, APIKey, ServiceProvider, FunctionType, PoetryImage
from image_api_key_validator import ImageAPIKeyValidator, get_user_image_api_info
from poetry_image_permissions import PoetryImagePermissions
from content_moderation_service import ContentModerationService, ModerationLevel, ModerationResult
from image_generation_rate_limiter import ImageGenerationRateLimiter


def test_api_key_validator():
    """测试API密钥验证器"""
    # 模拟数据库会话
    db_mock = Mock()
    
    # 创建测试用户
    user = User(
        id=uuid4(),
        username="test_user",
        email="test@example.com",
        role=UserRole.STUDENT
    )
    
    # 创建API密钥验证器
    validator = ImageAPIKeyValidator(db_mock)
    
    # 测试没有API密钥的情况
    db_mock.query.return_value.filter.return_value.first.return_value = None
    db_mock.query.return_value.filter.return_value.all.return_value = []
    
    has_key, provider, guidance = validator.validate_user_has_image_api_key(user)
    
    assert not has_key
    assert provider is None
    assert guidance is not None
    assert "title" in guidance
    assert "steps" in guidance
    
    print("✓ API密钥验证器测试通过")


def test_permissions():
    """测试权限验证"""
    # 模拟数据库会话
    db_mock = Mock()
    
    # 创建测试用户和图像
    user = User(
        id=uuid4(),
        username="test_user",
        role=UserRole.STUDENT
    )
    
    image = PoetryImage(
        id=uuid4(),
        user_id=user.id,
        poetry_id=uuid4(),
        image_url="https://example.com/image.jpg"
    )
    
    # 创建权限验证器
    permissions = PoetryImagePermissions(db_mock)
    
    # 模拟查询返回图像
    db_mock.query.return_value.filter.return_value.first.return_value = image
    
    # 测试图像所有权验证
    result = permissions.check_image_ownership(image.id, user)
    assert result == image
    
    print("✓ 权限验证测试通过")


def test_content_moderation():
    """测试内容审核"""
    # 模拟数据库会话
    db_mock = Mock()
    
    # 创建测试用户
    user = User(
        id=uuid4(),
        username="test_user",
        role=UserRole.STUDENT
    )
    
    # 创建内容审核服务
    moderation = ContentModerationService(db_mock, ModerationLevel.STANDARD)
    
    # 测试安全提示词
    safe_prompt = "一幅描绘春天山水的中国水墨画，体现诗词的意境美"
    result, details = moderation.moderate_prompt(safe_prompt, user)
    
    assert result == ModerationResult.APPROVED
    assert details["result"] == "approved"
    
    # 测试包含敏感词的提示词
    unsafe_prompt = "包含暴力和血腥场面的图像"
    result, details = moderation.moderate_prompt(unsafe_prompt, user)
    
    # 应该被拒绝或标记
    assert result in [ModerationResult.REJECTED, ModerationResult.FLAGGED]
    
    print("✓ 内容审核测试通过")


def test_rate_limiter():
    """测试速率限制"""
    # 创建速率限制器（不使用Redis）
    rate_limiter = ImageGenerationRateLimiter(redis_client=None)
    
    # 创建测试用户
    user = User(
        id=uuid4(),
        username="test_user",
        role=UserRole.STUDENT
    )
    
    # 测试初始状态（应该允许）
    allowed, info = rate_limiter.check_user_rate_limit(user)
    assert allowed
    assert "limits" in info
    
    # 记录生成尝试
    success = rate_limiter.record_generation_attempt(user)
    assert success
    
    # 获取配额信息
    quota_info = rate_limiter.get_quota_info(user)
    assert "limits" in quota_info
    assert "usage" in quota_info
    assert "remaining" in quota_info
    
    print("✓ 速率限制测试通过")


def test_integration():
    """集成测试"""
    # 模拟数据库会话
    db_mock = Mock()
    
    # 创建测试用户
    user = User(
        id=uuid4(),
        username="test_user",
        email="test@example.com",
        role=UserRole.TEACHER
    )
    
    # 测试获取用户图像API信息
    db_mock.query.return_value.filter.return_value.first.return_value = None
    db_mock.query.return_value.filter.return_value.all.return_value = []
    
    api_info = get_user_image_api_info(db_mock, user)
    
    assert "has_active_key" in api_info
    assert not api_info["has_active_key"]
    assert "guidance" in api_info
    
    print("✓ 集成测试通过")


if __name__ == "__main__":
    """运行基础测试"""
    print("开始安全组件测试...")
    
    try:
        test_api_key_validator()
        test_permissions()
        test_content_moderation()
        test_rate_limiter()
        test_integration()
        
        print("\n🎉 所有安全组件测试通过！")
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()