"""
测试加入班级 API
"""
import requests
import sys

def test_join_class_api(token, invite_code):
    """测试加入班级 API"""
    
    url = "http://localhost:8000/api/v1/classes/join"
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    data = {
        "invite_code": invite_code
    }
    
    print(f"测试加入班级 API")
    print(f"URL: {url}")
    print(f"邀请码: {invite_code}")
    print("=" * 60)
    
    try:
        response = requests.post(url, headers=headers, json=data, timeout=10)
        
        print(f"状态码: {response.status_code}")
        print(f"响应: {response.text}")
        
        if response.status_code == 201:
            print("\n✅ 加入班级成功!")
            result = response.json()
            print(f"班级ID: {result.get('class_id')}")
            print(f"状态: {result.get('status')}")
        else:
            print(f"\n❌ 加入班级失败")
            
    except Exception as e:
        print(f"❌ 请求异常: {e}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("使用方法:")
        print("  python test_join_class.py <token> <invite_code>")
        print()
        print("示例:")
        print("  python test_join_class.py eyJhbGc... ABC123")
        sys.exit(1)
    
    token = sys.argv[1]
    invite_code = sys.argv[2]
    
    test_join_class_api(token, invite_code)
