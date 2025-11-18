"""
验证API密钥管理模块
检查所有组件是否正确实现
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def verify_module():
    """验证模块完整性"""
    print("=" * 60)
    print("API密钥管理模块验证")
    print("=" * 60)
    
    checks_passed = 0
    checks_total = 0
    
    # 1. 检查加密服务
    print("\n1. 检查加密服务...")
    checks_total += 1
    try:
        from encryption_service import encryption_service, mask_api_key, mask_email
        
        # 测试加密解密
        test_key = "test-api-key-12345678"
        encrypted = encryption_service.encrypt(test_key)
        decrypted = encryption_service.decrypt(encrypted)
        assert test_key == decrypted, "加密解密不匹配"
        
        # 测试脱敏
        masked = mask_api_key(test_key)
        assert "***" in masked, "脱敏失败"
        
        print("✓ 加密服务正常")
        checks_passed += 1
    except Exception as e:
        print(f"✗ 加密服务异常: {e}")
    
    # 2. 检查路由模块
    print("\n2. 检查API密钥路由...")
    checks_total += 1
    try:
        from routers import api_keys_router
        
        # 检查路由是否有正确的端点
        routes = api_keys_router.router.routes
        route_paths = [r.path for r in routes]
        
        expected_routes = ["", "/{key_id}", "/{key_id}/activate", "/{key_id}/deactivate"]
        for expected in expected_routes:
            assert any(expected in path for path in route_paths), f"缺少路由: {expected}"
        
        print(f"✓ API密钥路由正常 (共 {len(routes)} 个端点)")
        checks_passed += 1
    except Exception as e:
        print(f"✗ API密钥路由异常: {e}")
    
    # 3. 检查数据模型
    print("\n3. 检查数据模型...")
    checks_total += 1
    try:
        from models import APIKey, ServiceProvider, FunctionType
        
        # 检查枚举值
        providers = [p.value for p in ServiceProvider]
        assert "modelscope" in providers, "缺少modelscope服务商"
        assert "zhipu" in providers, "缺少zhipu服务商"
        assert "openai" in providers, "缺少openai服务商"
        
        functions = [f.value for f in FunctionType]
        assert "text_generation" in functions, "缺少text_generation功能"
        assert "image_generation" in functions, "缺少image_generation功能"
        
        print(f"✓ 数据模型正常")
        print(f"  - 支持的服务商: {', '.join(providers)}")
        print(f"  - 支持的功能类型: {', '.join(functions)}")
        checks_passed += 1
    except Exception as e:
        print(f"✗ 数据模型异常: {e}")
    
    # 4. 检查Schemas
    print("\n4. 检查Pydantic模式...")
    checks_total += 1
    try:
        from schemas import APIKeyCreate, APIKeyResponse
        
        # 检查字段
        create_fields = APIKeyCreate.model_fields.keys()
        assert "provider" in create_fields, "缺少provider字段"
        assert "function_type" in create_fields, "缺少function_type字段"
        assert "api_key" in create_fields, "缺少api_key字段"
        
        response_fields = APIKeyResponse.model_fields.keys()
        assert "masked_key" in response_fields, "缺少masked_key字段"
        assert "is_active" in response_fields, "缺少is_active字段"
        
        print("✓ Pydantic模式正常")
        checks_passed += 1
    except Exception as e:
        print(f"✗ Pydantic模式异常: {e}")
    
    # 5. 检查主应用集成
    print("\n5. 检查主应用集成...")
    checks_total += 1
    try:
        from main import app
        
        # 检查路由是否注册
        app_routes = [r.path for r in app.routes]
        assert any("/api/v1/api-keys" in path for path in app_routes), "API密钥路由未注册"
        
        print("✓ 主应用集成正常")
        print(f"  - 总路由数: {len(app.routes)}")
        checks_passed += 1
    except Exception as e:
        print(f"✗ 主应用集成异常: {e}")
    
    # 6. 检查配置
    print("\n6. 检查配置...")
    checks_total += 1
    try:
        from config import settings
        
        assert settings.ENCRYPTION_KEY, "ENCRYPTION_KEY未配置"
        assert len(settings.ENCRYPTION_KEY) == 44, "ENCRYPTION_KEY长度不正确"
        
        print("✓ 配置正常")
        print(f"  - 加密密钥已配置: {settings.ENCRYPTION_KEY[:10]}...")
        checks_passed += 1
    except Exception as e:
        print(f"✗ 配置异常: {e}")
    
    # 7. 检查文档
    print("\n7. 检查文档...")
    checks_total += 1
    try:
        doc_files = [
            "API_KEY_MANAGEMENT.md",
            "generate_encryption_key.py",
            "test_api_keys.py"
        ]
        
        for doc_file in doc_files:
            file_path = os.path.join(os.path.dirname(__file__), doc_file)
            assert os.path.exists(file_path), f"缺少文件: {doc_file}"
        
        print("✓ 文档完整")
        print(f"  - 文档文件: {', '.join(doc_files)}")
        checks_passed += 1
    except Exception as e:
        print(f"✗ 文档检查异常: {e}")
    
    # 总结
    print("\n" + "=" * 60)
    print(f"验证结果: {checks_passed}/{checks_total} 项检查通过")
    print("=" * 60)
    
    if checks_passed == checks_total:
        print("\n✓✓✓ API密钥管理模块验证通过！")
        print("\n模块功能:")
        print("  ✓ 加密服务 (EncryptionService)")
        print("  ✓ API密钥CRUD操作")
        print("  ✓ 添加密钥API (支持多服务商和功能类型)")
        print("  ✓ 激活/停用密钥API")
        print("  ✓ 密钥列表查询API (脱敏显示)")
        print("\n支持的服务商:")
        print("  - ModelScope (魔搭)")
        print("  - Zhipu (智谱)")
        print("  - OpenAI")
        print("\n支持的功能类型:")
        print("  - 文本生成 (text_generation)")
        print("  - 图像生成 (image_generation)")
        return True
    else:
        print(f"\n✗✗✗ 验证失败: {checks_total - checks_passed} 项检查未通过")
        return False


if __name__ == "__main__":
    try:
        success = verify_module()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n✗ 验证过程出错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
