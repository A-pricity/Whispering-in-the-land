"""
API密钥管理集成测试
测试完整的API调用流程
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pytest


@pytest.mark.integration
def test_api_key_workflow():
    """测试完整的API密钥管理流程"""
    from fastapi.testclient import TestClient
    from main import app
    
    client = TestClient(app)
    print("=" * 60)
    print("API密钥管理集成测试")
    print("=" * 60)
    
    # 1. 注册用户
    print("\n1. 注册测试用户...")
    register_data = {
        "username": f"testuser_{uuid.uuid4().hex[:8]}",
        "email": f"test_{uuid.uuid4().hex[:8]}@example.com",
        "password": "testpass123",
        "role": "teacher"
    }
    
    register_response = client.post("/api/v1/auth/register", json=register_data)
    assert register_response.status_code == 201, f"注册失败: {register_response.text}"
    print(f"✓ 用户注册成功: {register_data['username']}")
    
    # 2. 登录获取token
    print("\n2. 登录获取token...")
    login_response = client.post("/api/v1/auth/login", json={
        "username": register_data["username"],
        "password": register_data["password"]
    })
    assert login_response.status_code == 200, f"登录失败: {login_response.text}"
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print(f"✓ 登录成功，获取token")
    
    # 3. 添加API密钥
    print("\n3. 添加API密钥...")
    key_data = {
        "provider": "modelscope",
        "function_type": "text_generation",
        "api_key": "test-modelscope-key-12345678",
        "name": "测试魔搭密钥"
    }
    
    create_response = client.post("/api/v1/api-keys", json=key_data, headers=headers)
    assert create_response.status_code == 201, f"创建密钥失败: {create_response.text}"
    key_id = create_response.json()["id"]
    masked_key = create_response.json()["masked_key"]
    print(f"✓ API密钥创建成功")
    print(f"  - ID: {key_id}")
    print(f"  - 脱敏显示: {masked_key}")
    print(f"  - 激活状态: {create_response.json()['is_active']}")
    
    # 4. 查看密钥列表
    print("\n4. 查看密钥列表...")
    list_response = client.get("/api/v1/api-keys", headers=headers)
    assert list_response.status_code == 200, f"查询列表失败: {list_response.text}"
    keys = list_response.json()
    assert len(keys) >= 1, "密钥列表为空"
    print(f"✓ 查询到 {len(keys)} 个密钥")
    
    # 5. 激活密钥
    print("\n5. 激活API密钥...")
    activate_response = client.put(f"/api/v1/api-keys/{key_id}/activate", headers=headers)
    assert activate_response.status_code == 200, f"激活失败: {activate_response.text}"
    assert activate_response.json()["is_active"] == True, "密钥未激活"
    print(f"✓ 密钥激活成功")
    
    # 6. 添加第二个密钥（同功能类型）
    print("\n6. 添加第二个密钥（同功能类型）...")
    key_data2 = {
        "provider": "zhipu",
        "function_type": "text_generation",
        "api_key": "test-zhipu-key-87654321",
        "name": "测试智谱密钥"
    }
    
    create_response2 = client.post("/api/v1/api-keys", json=key_data2, headers=headers)
    assert create_response2.status_code == 201, f"创建第二个密钥失败: {create_response2.text}"
    key_id2 = create_response2.json()["id"]
    print(f"✓ 第二个密钥创建成功: {key_id2}")
    
    # 7. 激活第二个密钥（应自动停用第一个）
    print("\n7. 激活第二个密钥...")
    activate_response2 = client.put(f"/api/v1/api-keys/{key_id2}/activate", headers=headers)
    assert activate_response2.status_code == 200, f"激活第二个密钥失败: {activate_response2.text}"
    print(f"✓ 第二个密钥激活成功")
    
    # 验证第一个密钥已停用
    get_response = client.get(f"/api/v1/api-keys/{key_id}", headers=headers)
    assert get_response.json()["is_active"] == False, "第一个密钥应该被自动停用"
    print(f"✓ 第一个密钥已自动停用")
    
    # 8. 停用密钥
    print("\n8. 手动停用密钥...")
    deactivate_response = client.put(f"/api/v1/api-keys/{key_id2}/deactivate", headers=headers)
    assert deactivate_response.status_code == 200, f"停用失败: {deactivate_response.text}"
    assert deactivate_response.json()["is_active"] == False, "密钥未停用"
    print(f"✓ 密钥停用成功")
    
    # 9. 删除密钥
    print("\n9. 删除API密钥...")
    delete_response = client.delete(f"/api/v1/api-keys/{key_id}", headers=headers)
    assert delete_response.status_code == 204, f"删除失败: {delete_response.text}"
    print(f"✓ 密钥删除成功")
    
    # 验证密钥已删除
    get_deleted_response = client.get(f"/api/v1/api-keys/{key_id}", headers=headers)
    assert get_deleted_response.status_code == 404, "已删除的密钥仍可访问"
    print(f"✓ 验证密钥已删除")
    
    # 10. 测试错误情况
    print("\n10. 测试错误处理...")
    
    # 不支持的服务商
    invalid_provider_response = client.post("/api/v1/api-keys", json={
        "provider": "invalid_provider",
        "function_type": "text_generation",
        "api_key": "test-key",
        "name": "测试"
    }, headers=headers)
    assert invalid_provider_response.status_code == 400, "应该拒绝无效的服务商"
    print(f"✓ 正确拒绝无效的服务商")
    
    # 不支持的功能类型
    invalid_function_response = client.post("/api/v1/api-keys", json={
        "provider": "modelscope",
        "function_type": "invalid_function",
        "api_key": "test-key",
        "name": "测试"
    }, headers=headers)
    assert invalid_function_response.status_code == 400, "应该拒绝无效的功能类型"
    print(f"✓ 正确拒绝无效的功能类型")
    
    # 访问不存在的密钥
    not_found_response = client.get(f"/api/v1/api-keys/{uuid.uuid4()}", headers=headers)
    assert not_found_response.status_code == 404, "应该返回404"
    print(f"✓ 正确处理不存在的密钥")
    
    print("\n" + "=" * 60)
    print("✓✓✓ 所有集成测试通过！")
    print("=" * 60)


if __name__ == "__main__":
    try:
        test_api_key_workflow()
        print("\n✓ API密钥管理模块集成测试全部通过！")
    except AssertionError as e:
        print(f"\n✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ 测试出错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        pass
