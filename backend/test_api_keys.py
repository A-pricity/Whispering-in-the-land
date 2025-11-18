"""
API密钥管理模块测试脚本
"""
import sys
import os

# 添加backend目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from encryption_service import encryption_service, mask_api_key


def test_encryption():
    """测试加密解密功能"""
    print("=" * 60)
    print("测试加密解密功能")
    print("=" * 60)
    
    # 测试数据
    test_keys = [
        "sk-1234567890abcdef",
        "zhipu-api-key-test-12345",
        "modelscope-key-abcdefghijklmnop"
    ]
    
    for original_key in test_keys:
        print(f"\n原始密钥: {original_key}")
        
        # 加密
        encrypted = encryption_service.encrypt(original_key)
        print(f"加密后: {encrypted[:50]}...")
        
        # 解密
        decrypted = encryption_service.decrypt(encrypted)
        print(f"解密后: {decrypted}")
        
        # 验证
        assert original_key == decrypted, "加密解密不匹配！"
        print("✓ 加密解密验证通过")
        
        # 脱敏显示
        masked = mask_api_key(original_key)
        print(f"脱敏显示: {masked}")
    
    print("\n" + "=" * 60)
    print("✓ 所有加密解密测试通过！")
    print("=" * 60)


def test_masking():
    """测试脱敏功能"""
    print("\n" + "=" * 60)
    print("测试脱敏功能")
    print("=" * 60)
    
    test_cases = [
        ("sk-1234567890abcdef", "sk-1***cdef"),
        ("short", "***"),
        ("12345678", "***"),
        ("123456789", "1234***789"),
    ]
    
    for original, expected in test_cases:
        masked = mask_api_key(original)
        print(f"原始: {original:30} -> 脱敏: {masked:20} (期望: {expected})")
        if len(original) > 8:
            assert masked.startswith(original[:4]), f"脱敏失败: {masked}"
            assert masked.endswith(original[-4:]), f"脱敏失败: {masked}"
    
    print("\n" + "=" * 60)
    print("✓ 所有脱敏测试通过！")
    print("=" * 60)


if __name__ == "__main__":
    try:
        test_encryption()
        test_masking()
        print("\n✓✓✓ 所有测试通过！API密钥管理模块工作正常。")
    except Exception as e:
        print(f"\n✗✗✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
