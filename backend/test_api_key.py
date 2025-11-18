"""
测试 API 密钥是否正确配置和解密
"""
import sys
from database import SessionLocal
from models import APIKey, FunctionType, ServiceProvider
from encryption_service import encryption_service

def test_api_keys():
    db = SessionLocal()
    try:
        # 查询图像生成的 API 密钥
        keys = db.query(APIKey).filter(
            APIKey.function_type == FunctionType.IMAGE_GENERATION,
            APIKey.is_active == True
        ).all()
        
        if not keys:
            print("❌ 没有找到激活的图像生成 API 密钥")
            return
        
        print(f"✅ 找到 {len(keys)} 个激活的图像生成 API 密钥\n")
        
        for key in keys:
            print(f"服务商: {key.provider.value}")
            print(f"功能类型: {key.function_type.value}")
            print(f"名称: {key.name or '未命名'}")
            print(f"是否激活: {key.is_active}")
            
            try:
                # 尝试解密
                decrypted = encryption_service.decrypt(key.encrypted_key)
                print(f"✅ 解密成功")
                print(f"密钥长度: {len(decrypted)} 字符")
                print(f"密钥前缀: {decrypted[:10]}...")
                print(f"密钥后缀: ...{decrypted[-10:]}")
                
                # 检查密钥格式
                if key.provider == ServiceProvider.MODELSCOPE:
                    if not decrypted or len(decrypted) < 20:
                        print("⚠️  警告: 魔搭 API 密钥长度似乎太短")
                    else:
                        print("✅ 密钥格式看起来正常")
                        
            except Exception as e:
                print(f"❌ 解密失败: {e}")
            
            print("-" * 50)
            
    finally:
        db.close()

if __name__ == "__main__":
    test_api_keys()
