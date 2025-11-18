"""
测试课程设计搜索和筛选功能
"""
import requests
import json
from typing import Optional

# 配置
BASE_URL = "http://localhost:8000"
API_BASE = f"{BASE_URL}/api/v1"

def test_search_and_filter(token: str):
    """
    测试搜索和筛选功能
    
    Args:
        token: 认证令牌
    """
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    print("=" * 60)
    print("测试课程设计搜索和筛选功能")
    print("=" * 60)
    
    # 测试1: 获取所有课程设计（默认排序）
    print("\n1. 获取所有课程设计（默认按创建时间降序）")
    response = requests.get(f"{API_BASE}/course-designs", headers=headers)
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"总数: {data['total']}, 当前页: {data['page']}, 每页数量: {data['page_size']}, 总页数: {data['total_pages']}")
        print(f"返回数量: {len(data['items'])}")
        if data['items']:
            print(f"第一条: {data['items'][0]['title']} - {data['items'][0]['created_at']}")
    else:
        print(f"错误: {response.text}")
    
    # 测试2: 按主题搜索
    print("\n2. 按主题搜索（search=唐诗）")
    response = requests.get(
        f"{API_BASE}/course-designs",
        params={"search": "唐诗"},
        headers=headers
    )
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"总数: {data['total']}, 返回数量: {len(data['items'])}")
        for item in data['items'][:3]:  # 显示前3条
            print(f"  - {item['title']} (主题: {item['theme']})")
    else:
        print(f"错误: {response.text}")
    
    # 测试3: 按年级筛选
    print("\n3. 按年级筛选（grade=high）")
    response = requests.get(
        f"{API_BASE}/course-designs",
        params={"grade": "high"},
        headers=headers
    )
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"总数: {data['total']}, 返回数量: {len(data['items'])}")
        for item in data['items'][:3]:  # 显示前3条
            print(f"  - {item['title']} (年级: {item['grade_level_display']})")
    else:
        print(f"错误: {response.text}")
    
    # 测试4: 按主题排序（升序）
    print("\n4. 按主题排序（sort=theme&order=asc）")
    response = requests.get(
        f"{API_BASE}/course-designs",
        params={"sort": "theme", "order": "asc"},
        headers=headers
    )
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"总数: {data['total']}, 返回数量: {len(data['items'])}")
        for item in data['items'][:5]:  # 显示前5条
            print(f"  - {item['theme']}")
    else:
        print(f"错误: {response.text}")
    
    # 测试5: 按标题排序（升序）- 新增测试
    print("\n5. 按标题排序（sort=title&order=asc）")
    response = requests.get(
        f"{API_BASE}/course-designs",
        params={"sort": "title", "order": "asc"},
        headers=headers
    )
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"总数: {data['total']}, 返回数量: {len(data['items'])}")
        for item in data['items'][:3]:  # 显示前3条
            print(f"  - {item['title']}")
    else:
        print(f"错误: {response.text}")
    
    # 测试6: 按创建时间排序（升序）
    print("\n6. 按创建时间排序（sort=created_at&order=asc）")
    response = requests.get(
        f"{API_BASE}/course-designs",
        params={"sort": "created_at", "order": "asc"},
        headers=headers
    )
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"总数: {data['total']}, 返回数量: {len(data['items'])}")
        for item in data['items'][:3]:  # 显示前3条
            print(f"  - {item['title']} - {item['created_at']}")
    else:
        print(f"错误: {response.text}")
    
    # 测试7: 组合查询（搜索 + 筛选 + 排序）
    print("\n7. 组合查询（search=诗&grade=high&sort=theme&order=asc）")
    response = requests.get(
        f"{API_BASE}/course-designs",
        params={
            "search": "诗",
            "grade": "high",
            "sort": "theme",
            "order": "asc"
        },
        headers=headers
    )
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"总数: {data['total']}, 返回数量: {len(data['items'])}")
        for item in data['items'][:3]:  # 显示前3条
            print(f"  - {item['title']} (主题: {item['theme']}, 年级: {item['grade_level_display']})")
    else:
        print(f"错误: {response.text}")
    
    # 测试8: 分页查询（使用新的page参数）
    print("\n8. 分页查询（page=1&page_size=5）")
    response = requests.get(
        f"{API_BASE}/course-designs",
        params={"page": 1, "page_size": 5},
        headers=headers
    )
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"总数: {data['total']}, 当前页: {data['page']}, 每页数量: {data['page_size']}, 总页数: {data['total_pages']}")
        print(f"返回数量: {len(data['items'])}")
    else:
        print(f"错误: {response.text}")
    
    # 测试9: 第二页数据
    print("\n9. 获取第二页数据（page=2&page_size=5）")
    response = requests.get(
        f"{API_BASE}/course-designs",
        params={"page": 2, "page_size": 5},
        headers=headers
    )
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"总数: {data['total']}, 当前页: {data['page']}, 每页数量: {data['page_size']}, 总页数: {data['total_pages']}")
        print(f"返回数量: {len(data['items'])}")
    else:
        print(f"错误: {response.text}")
    
    # 测试10: 无效的排序字段
    print("\n10. 测试无效的排序字段（sort=invalid）")
    response = requests.get(
        f"{API_BASE}/course-designs",
        params={"sort": "invalid"},
        headers=headers
    )
    print(f"状态码: {response.status_code}")
    if response.status_code == 400:
        print(f"正确返回错误: {response.json()['detail']}")
    else:
        print(f"响应: {response.text}")
    
    # 测试11: 无效的排序方向
    print("\n11. 测试无效的排序方向（order=invalid）")
    response = requests.get(
        f"{API_BASE}/course-designs",
        params={"order": "invalid"},
        headers=headers
    )
    print(f"状态码: {response.status_code}")
    if response.status_code == 400:
        print(f"正确返回错误: {response.json()['detail']}")
    else:
        print(f"响应: {response.text}")
    
    # 测试12: 无效的年级
    print("\n12. 测试无效的年级（grade=invalid）")
    response = requests.get(
        f"{API_BASE}/course-designs",
        params={"grade": "invalid"},
        headers=headers
    )
    print(f"状态码: {response.status_code}")
    if response.status_code == 400:
        print(f"正确返回错误: {response.json()['detail']}")
    else:
        print(f"响应: {response.text}")
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)


def login(username: str, password: str) -> Optional[str]:
    """
    登录并获取令牌
    
    Args:
        username: 用户名
        password: 密码
        
    Returns:
        访问令牌，如果登录失败则返回 None
    """
    response = requests.post(
        f"{API_BASE}/auth/login",
        data={
            "username": username,
            "password": password
        }
    )
    
    if response.status_code == 200:
        return response.json()["access_token"]
    else:
        print(f"登录失败: {response.text}")
        return None


if __name__ == "__main__":
    print("请输入教师账号信息进行测试")
    username = input("用户名: ").strip()
    password = input("密码: ").strip()
    
    if not username or not password:
        print("用户名和密码不能为空")
        exit(1)
    
    # 登录
    print("\n正在登录...")
    token = login(username, password)
    
    if token:
        print("登录成功！\n")
        # 运行测试
        test_search_and_filter(token)
    else:
        print("登录失败，无法继续测试")
