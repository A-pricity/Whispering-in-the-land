"""
验证 Pydantic v2 修复
"""
from pydantic import BaseModel
from datetime import datetime
from uuid import uuid4

class TestModel(BaseModel):
    id: str
    name: str
    created_at: datetime

# 测试 model_dump()
print("测试 Pydantic v2 API...")
print("=" * 60)

model = TestModel(
    id=str(uuid4()),
    name="测试",
    created_at=datetime.now()
)

print("\n1. 测试 model_dump():")
try:
    data = model.model_dump()
    print(f"   ✅ 成功: {type(data)}")
    print(f"   数据: {data}")
except Exception as e:
    print(f"   ❌ 失败: {e}")

print("\n2. 测试 model_dump_json():")
try:
    json_str = model.model_dump_json()
    print(f"   ✅ 成功: {type(json_str)}")
    print(f"   JSON: {json_str}")
except Exception as e:
    print(f"   ❌ 失败: {e}")

print("\n3. 测试旧的 dict() 方法:")
try:
    data = model.dict()
    print(f"   ⚠️  dict() 仍然可用（但已弃用）")
except AttributeError as e:
    print(f"   ❌ dict() 不可用: {e}")
except Exception as e:
    print(f"   ❌ 其他错误: {e}")

print("\n" + "=" * 60)
print("验证完成")
print("\n建议:")
print("- 如果 model_dump() 成功，说明 Pydantic v2 工作正常")
print("- 如果 dict() 失败，说明必须使用 model_dump()")
print("- 重启后端服务以应用修复")
