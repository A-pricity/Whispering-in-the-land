"""
验证大纲内容管理端点
"""
import sys
from fastapi.testclient import TestClient

# 导入应用
from main import app

client = TestClient(app)

def test_endpoints_exist():
    """验证端点是否存在"""
    print("验证大纲内容管理端点...")
    
    # 测试PATCH端点是否存在（未授权应返回401或403）
    response = client.patch("/api/v1/syllabi/00000000-0000-0000-0000-000000000000")
    print(f"✓ PATCH /api/v1/syllabi/{{id}} 端点存在 (状态码: {response.status_code})")
    assert response.status_code in [401, 403, 422], f"预期401/403/422，实际: {response.status_code}"
    
    # 测试AI聊天端点是否存在（未授权应返回401或403）
    response = client.post("/api/v1/syllabi/00000000-0000-0000-0000-000000000000/ai-chat")
    print(f"✓ POST /api/v1/syllabi/{{id}}/ai-chat 端点存在 (状态码: {response.status_code})")
    assert response.status_code in [401, 403, 422], f"预期401/403/422，实际: {response.status_code}"
    
    print("\n✅ 所有端点验证通过！")
    return True

def test_schemas_exist():
    """验证schemas是否存在"""
    print("\n验证数据模型...")
    
    from schemas import (
        SyllabusContentUpdate,
        SyllabusAIChatRequest,
        SyllabusAIChatResponse,
        SyllabusDetailResponse
    )
    
    print("✓ SyllabusContentUpdate 模型存在")
    print("✓ SyllabusAIChatRequest 模型存在")
    print("✓ SyllabusAIChatResponse 模型存在")
    print("✓ SyllabusDetailResponse 模型存在")
    
    # 验证SyllabusDetailResponse包含original_content字段
    fields = SyllabusDetailResponse.__fields__
    assert 'original_content' in fields, "SyllabusDetailResponse缺少original_content字段"
    print("✓ SyllabusDetailResponse 包含 original_content 字段")
    
    print("\n✅ 所有数据模型验证通过！")
    return True

def test_model_field():
    """验证模型字段"""
    print("\n验证数据库模型...")
    
    from models import Syllabus
    from sqlalchemy import inspect
    
    # 检查Syllabus模型是否有original_content字段
    mapper = inspect(Syllabus)
    columns = [col.key for col in mapper.columns]
    
    assert 'original_content' in columns, "Syllabus模型缺少original_content字段"
    print("✓ Syllabus 模型包含 original_content 字段")
    
    print("\n✅ 数据库模型验证通过！")
    return True

if __name__ == "__main__":
    try:
        test_endpoints_exist()
        test_schemas_exist()
        test_model_field()
        print("\n" + "="*50)
        print("🎉 所有验证测试通过！")
        print("="*50)
        sys.exit(0)
    except AssertionError as e:
        print(f"\n❌ 验证失败: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
