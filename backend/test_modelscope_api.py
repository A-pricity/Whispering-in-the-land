"""
直接测试魔搭 API 调用
"""
import requests
from database import SessionLocal
from models import APIKey, FunctionType, ServiceProvider
from encryption_service import encryption_service

def test_modelscope_api():
    db = SessionLocal()
    try:
        # 获取魔搭 API 密钥
        key = db.query(APIKey).filter(
            APIKey.provider == ServiceProvider.MODELSCOPE,
            APIKey.function_type == FunctionType.IMAGE_GENERATION,
            APIKey.is_active == True
        ).first()
        
        if not key:
            print("❌ 没有找到激活的魔搭 API 密钥")
            return
        
        # 解密密钥
        api_key = encryption_service.decrypt(key.encrypted_key)
        print(f"✅ 找到 API 密钥")
        print(f"密钥长度: {len(api_key)}")
        print(f"密钥格式: {api_key[:10]}...{api_key[-10:]}")
        print()
        
        # 测试 API 调用
        print("🔄 测试魔搭 API 调用...")
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        print(f"请求头: Authorization: Bearer {api_key[:15]}...")
        print()
        
        # 使用魔搭社区的文生图 API（正确的端点和模型）
        response = requests.post(
            "https://api-inference.modelscope.cn/v1/images/generations",
            headers=headers,
            json={
                "model": "black-forest-labs/FLUX.1-Krea-dev",  # 使用你提供的模型 ID
                "prompt": "一只可爱的小猫"
            },
            timeout=60
        )
        
        print(f"响应状态码: {response.status_code}")
        print(f"响应内容: {response.text[:500]}")
        
        if response.status_code == 200:
            print("\n✅ API 调用成功！")
            result = response.json()
            print(f"响应结构: {list(result.keys())}")
            if result.get('Data'):
                print(f"Data 结构: {list(result['Data'].keys()) if isinstance(result['Data'], dict) else type(result['Data'])}")
        else:
            print(f"\n❌ API 调用失败")
            print(f"错误详情: {response.text}")
            
            # 检查常见问题
            if response.status_code == 401:
                print("\n可能的原因:")
                print("1. API 密钥格式不正确")
                print("2. API 密钥已过期或被禁用")
                print("3. API 密钥没有图像生成权限")
                print("\n请检查:")
                print("- 访问 https://www.modelscope.cn/my/myaccesstoken")
                print("- 确认 API 密钥是否正确")
                print("- 确认账户是否有推理 API 权限")
                
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        db.close()

if __name__ == "__main__":
    test_modelscope_api()
