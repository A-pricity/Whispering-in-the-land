"""
测试大纲内容更新 PATCH 请求
"""
import requests
import json

def test_patch_syllabus():
    """测试 PATCH 请求更新大纲内容"""
    
    # 配置
    base_url = "http://localhost:8000/api/v1"
    syllabus_id = "0374c4c5-ef49-4c1c-a5fc-f149d67f403b"  # 替换为实际的大纲ID
    
    # 注意：需要先登录获取 token
    # 这里使用测试 token，实际使用时需要先调用登录接口
    token = "your_test_token_here"
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Origin": "http://localhost:8080"
    }
    
    data = {
        "original_content": "这是测试更新的内容\n\n# 测试标题\n\n测试段落"
    }
    
    print("=" * 60)
    print("测试大纲内容更新")
    print("=" * 60)
    print(f"URL: {base_url}/syllabi/{syllabus_id}")
    print(f"Method: PATCH")
    print(f"Headers: {json.dumps(headers, indent=2, ensure_ascii=False)}")
    print(f"Data: {json.dumps(data, indent=2, ensure_ascii=False)}")
    print("=" * 60)
    
    try:
        # 先测试 OPTIONS 请求
        print("\n1. 测试 OPTIONS 预检请求...")
        options_headers = {
            "Origin": "http://localhost:8080",
            "Access-Control-Request-Method": "PATCH",
            "Access-Control-Request-Headers": "authorization,content-type"
        }
        
        options_response = requests.options(
            f"{base_url}/syllabi/{syllabus_id}",
            headers=options_headers
        )
        
        print(f"   状态码: {options_response.status_code}")
        print(f"   CORS 头:")
        for key, value in options_response.headers.items():
            if key.lower().startswith('access-control'):
                print(f"     {key}: {value}")
        
        if options_response.status_code == 200:
            print("   ✅ OPTIONS 请求成功")
        else:
            print(f"   ❌ OPTIONS 请求失败: {options_response.status_code}")
            return
        
        # 测试实际的 PATCH 请求
        print("\n2. 测试 PATCH 请求...")
        print("   注意：此测试需要有效的认证 token")
        print("   如果没有 token，请先运行登录测试获取 token")
        
        # 如果没有提供 token，跳过实际请求
        if token == "your_test_token_here":
            print("   ⚠️  未提供有效 token，跳过实际 PATCH 请求")
            print("\n如何获取 token:")
            print("   1. 使用浏览器登录系统")
            print("   2. 打开开发者工具 -> Application -> Local Storage")
            print("   3. 找到 'auth' 键，复制其中的 'token' 值")
            print("   4. 将 token 值替换到此脚本中")
            return
        
        patch_response = requests.patch(
            f"{base_url}/syllabi/{syllabus_id}",
            headers=headers,
            json=data
        )
        
        print(f"   状态码: {patch_response.status_code}")
        print(f"   响应头:")
        for key, value in patch_response.headers.items():
            print(f"     {key}: {value}")
        
        print(f"\n   响应体:")
        try:
            response_data = patch_response.json()
            print(json.dumps(response_data, indent=2, ensure_ascii=False))
        except:
            print(patch_response.text)
        
        if patch_response.status_code == 200:
            print("\n   ✅ PATCH 请求成功")
        else:
            print(f"\n   ❌ PATCH 请求失败: {patch_response.status_code}")
            
    except requests.exceptions.ConnectionError:
        print("\n❌ 无法连接到服务器")
        print("   请确保后端服务正在运行: python backend/main.py")
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_patch_syllabus()
