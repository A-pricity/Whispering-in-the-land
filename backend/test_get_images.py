"""
测试获取图像列表 API
"""
from database import SessionLocal
from models import User, PoetryImage
from image_generation_service import ImageGenerationService
from schemas import PoetryImageResponse

def test_get_images():
    db = SessionLocal()
    try:
        # 获取第一个用户
        user = db.query(User).first()
        if not user:
            print("❌ 没有找到用户")
            return
        
        print(f"✅ 测试用户: {user.username}")
        
        # 获取图像列表
        service = ImageGenerationService(db)
        images, total = service.get_user_images(
            user_id=user.id,
            filters={},
            page=1,
            page_size=10
        )
        
        print(f"✅ 找到 {total} 个图像")
        
        if images:
            print("\n图像列表:")
            for image in images:
                print(f"\n图像 ID: {image.id}")
                print(f"  诗词 ID: {image.poetry_id}")
                print(f"  URL: {image.image_url[:50]}...")
                print(f"  风格: {image.style}")
                print(f"  尺寸: {image.size}")
                
                # 测试转换为响应模型
                try:
                    response = PoetryImageResponse.model_validate(image)
                    print(f"  ✅ 转换为响应模型成功")
                except Exception as e:
                    print(f"  ❌ 转换失败: {e}")
                    # 检查缺失的字段
                    required_fields = ['id', 'poetry_id', 'user_id', 'image_url', 'generation_type', 
                                     'prompt', 'style', 'size', 'quality', 'provider', 'version',
                                     'is_shared_to_class', 'is_public', 'view_count', 'is_approved']
                    for field in required_fields:
                        if not hasattr(image, field):
                            print(f"    缺失字段: {field}")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        db.close()

if __name__ == "__main__":
    test_get_images()
