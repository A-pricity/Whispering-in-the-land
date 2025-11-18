"""
测试 CORS 预检请求修复
"""
import requests

def test_options_request():
    """测试 OPTIONS 请求"""
    url = "http://localhost:8000/api/v1/syllabi/test-id"
    headers = {
        "Origin": "http://localhost:8080",
        "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Headers": "authorization,content-type"
    }
    
    print("测试 OPTIONS 请求...")
    print(f"URL: {url}")
    print(f"Headers: {headers}\n")
    
    try:
        response = requests.options(url, headers=headers)
        
        print(f"状态码: {response.status_code}")
        print(f"状态文本: {response.reason}\n")
        
        print("响应头:")
        for key, value in response.headers.items():
            if key.lower().startswith('access-control'):
                print(f"  {key}: {value}")
        
        if response.status_code == 200:
            print("\n✅ OPTIONS 请求成功!")
            
            # 检查必要的 CORS 头
            required_headers = [
                'access-control-allow-origin',
                'access-control-allow-methods',
                'access-control-allow-headers'
            ]
            
            missing_headers = []
            for header in required_headers:
                if header not in response.headers:
                    missing_headers.append(header)
            
            if missing_headers:
                print(f"\n⚠️  缺少必要的 CORS 头: {', '.join(missing_headers)}")
            else:
                print("✅ 所有必要的 CORS 头都存在")
        else:
            print(f"\n❌ OPTIONS 请求失败: {response.status_code}")
            
    except requests.exceptions.ConnectionError:
        print("❌ 无法连接到服务器，请确保后端服务正在运行")
    except Exception as e:
        print(f"❌ 测试失败: {e}")

if __name__ == "__main__":
    test_options_request()
