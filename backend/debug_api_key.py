"""
调试 API 密钥存储和解密
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal
from models import APIKey, FunctionType
from encryption_service import encryption_service
import requests

def debug_user_api_keys(user_id: str):
    """调试用户的 API 密钥"""
    db = SessionLocal()
    
    try:
        # 查询用户的所有 API 密钥
        api_keys = db.query(APIKey).filter(
            APIKey.user_id == user_id
        ).all()
        
        print(f"找到 {len(api_keys)} 个 API 密钥")
        print("=" * 80)
        
        for key in api_keys:
            print(f"\n密钥 ID: {key.id}")
            print(f"服务商: {key.provider.value}")
            print(f"功能类型: {key.function_type.value}")
            print(f"名称: {key.name}")
            print(f"是否激活: {key.is_active}")
            print(f"加密后的密钥 (前50字符): {key.encrypted_key[:50]}...")
            
            # 尝试解密
            try:
                decrypted = encryption_service.decrypt(key.encrypted_key)
                print(f"解密成功!")
                print(f"解密后的密钥长度: {len(decrypted)}")
                print(f"解密后的密钥 (前10字符): {decrypted[:10]}...")
                print(f"解密后的密钥 (后10字符): ...{decrypted[-10:]}")
                
                # 检查是否有前后空格
                if decrypted != decrypted.strip():
                    print("⚠️  警告: 密钥前后有空格!")
                    print(f"   原始长度: {len(decrypted)}")
                    print(f"   去除空格后长度: {len(decrypted.strip())}")
                
                # 如果是 ModelScope，测试 API 调用
                if key.provider.value == "modelscope" and key.is_active:
                    print("\n测试 ModelScope API 调用...")
                    test_modelscope_api(decrypted.strip())
                
                # 如果是智谱，测试 API 调用
                if key.provider.value == "zhipu" and key.is_active:
                    print("\n测试智谱 API 调用...")
                    test_zhipu_api(decrypted.strip())
                    
            except Exception as e:
                print(f"❌ 解密失败: {e}")
            
            print("-" * 80)
            
    finally:
        db.close()


def test_modelscope_api(api_key: str):
    """测试 ModelScope 推理 API"""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "Qwen/Qwen2.5-72B-Instruct",
        "messages": [
            {"role": "user", "content": "你好"}
        ],
        "max_tokens": 100,
        "temperature": 0.7
    }
    
    try:
        response = requests.post(
            "https://api-inference.modelscope.cn/v1/chat/completions",
            headers=headers,
            json=data,
            timeout=10
        )
        
        print(f"状态码: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ API 调用成功!")
            result = response.json()
            if 'choices' in result:
                print(f"响应内容: {result['choices'][0]['message']['content']}")
        else:
            print(f"❌ API 调用失败")
            print(f"响应: {response.text[:200]}")
            
    except Exception as e:
        print(f"❌ 请求异常: {e}")


def test_zhipu_api(api_key: str):
    """测试智谱 API"""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "glm-4",
        "messages": [{"role": "user", "content": "你好"}]
    }
    
    try:
        response = requests.post(
            "https://open.bigmodel.cn/api/paas/v4/chat/completions",
            headers=headers,
            json=data,
            timeout=10
        )
        
        print(f"状态码: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ API 调用成功!")
            result = response.json()
            if 'choices' in result:
                print(f"响应内容: {result['choices'][0]['message']['content']}")
        else:
            print(f"❌ API 调用失败")
            print(f"响应: {response.text[:200]}")
            
    except Exception as e:
        print(f"❌ 请求异常: {e}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("使用方法:")
        print("  python debug_api_key.py <用户ID>")
        print()
        print("示例:")
        print("  python debug_api_key.py 6a341339-7041-4829-a38f-894c676b98e3")
        sys.exit(1)
    
    user_id = sys.argv[1]
    print(f"调试用户 {user_id} 的 API 密钥")
    print("=" * 80)
    debug_user_api_keys(user_id)
