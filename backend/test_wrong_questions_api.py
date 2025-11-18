"""
简单测试错题本API的统计逻辑
"""
import requests
import json

# 配置
BASE_URL = "http://localhost:8000/api/v1"

def test_wrong_questions_stats():
    """测试错题统计"""
    
    # 1. 登录（需要替换为实际的用户名和密码）
    print("请输入测试用户的登录信息：")
    username = input("用户名: ")
    password = input("密码: ")
    
    login_response = requests.post(
        f"{BASE_URL}/auth/login",
        data={"username": username, "password": password}
    )
    
    if login_response.status_code != 200:
        print(f"登录失败: {login_response.text}")
        return
    
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    # 2. 测试无筛选条件
    print("\n=== 测试1: 无筛选条件 ===")
    response = requests.get(f"{BASE_URL}/wrong-questions", headers=headers)
    if response.status_code == 200:
        data = response.json()
        print(f"总错题数: {data['total']}")
        print(f"已掌握: {data['mastered_count']}")
        print(f"待掌握: {data['total'] - data['mastered_count']}")
        print(f"返回的题目数: {len(data['items'])}")
        
        # 验证列表中的掌握状态
        mastered_in_list = sum(1 for item in data['items'] if item['is_mastered'])
        not_mastered_in_list = sum(1 for item in data['items'] if not item['is_mastered'])
        print(f"列表中已掌握: {mastered_in_list}")
        print(f"列表中待掌握: {not_mastered_in_list}")
    else:
        print(f"请求失败: {response.text}")
    
    # 3. 测试筛选已掌握
    print("\n=== 测试2: 筛选已掌握 ===")
    response = requests.get(
        f"{BASE_URL}/wrong-questions?is_mastered=true",
        headers=headers
    )
    if response.status_code == 200:
        data = response.json()
        print(f"总错题数: {data['total']}")
        print(f"已掌握: {data['mastered_count']}")
        print(f"待掌握: {data['total'] - data['mastered_count']}")
        print(f"返回的题目数: {len(data['items'])}")
        
        # 验证所有题目都是已掌握
        all_mastered = all(item['is_mastered'] for item in data['items'])
        print(f"所有题目都已掌握: {all_mastered}")
    else:
        print(f"请求失败: {response.text}")
    
    # 4. 测试筛选未掌握
    print("\n=== 测试3: 筛选未掌握 ===")
    response = requests.get(
        f"{BASE_URL}/wrong-questions?is_mastered=false",
        headers=headers
    )
    if response.status_code == 200:
        data = response.json()
        print(f"总错题数: {data['total']}")
        print(f"已掌握: {data['mastered_count']}")
        print(f"待掌握: {data['total'] - data['mastered_count']}")
        print(f"返回的题目数: {len(data['items'])}")
        
        # 验证所有题目都是未掌握
        all_not_mastered = all(not item['is_mastered'] for item in data['items'])
        print(f"所有题目都未掌握: {all_not_mastered}")
    else:
        print(f"请求失败: {response.text}")


if __name__ == "__main__":
    test_wrong_questions_stats()
