"""
测试测验创建API
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import requests
import json
from uuid import uuid4

# 配置
BASE_URL = "http://localhost:8000/api/v1"

def test_quiz_create():
    """测试创建测验"""
    
    # 1. 登录获取token
    print("1. 登录...")
    login_response = requests.post(f"{BASE_URL}/auth/login", json={
        "username": "teacher1",
        "password": "password123"
    })
    
    if login_response.status_code != 200:
        print(f"登录失败: {login_response.status_code}")
        print(login_response.text)
        return
    
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("✓ 登录成功")
    
    # 2. 获取一首诗词
    print("\n2. 获取诗词...")
    poetry_response = requests.get(f"{BASE_URL}/poetry", headers=headers)
    
    if poetry_response.status_code != 200:
        print(f"获取诗词失败: {poetry_response.status_code}")
        return
    
    poetries = poetry_response.json()
    if not poetries:
        print("没有可用的诗词")
        return
    
    poetry_id = poetries[0]["id"]
    print(f"✓ 获取诗词成功: {poetries[0]['title']}")
    
    # 3. 获取该诗词的练习题
    print("\n3. 获取练习题...")
    exercise_response = requests.get(
        f"{BASE_URL}/exercises",
        params={"poetry_id": poetry_id},
        headers=headers
    )
    
    if exercise_response.status_code != 200:
        print(f"获取练习题失败: {exercise_response.status_code}")
        return
    
    exercises = exercise_response.json()
    if not exercises:
        print("该诗词没有练习题")
        return
    
    print(f"✓ 获取练习题成功: {len(exercises)} 道")
    
    # 4. 构建测验数据（模拟前端）
    print("\n4. 构建测验数据...")
    
    questions_data = []
    for idx, exercise in enumerate(exercises[:3]):  # 只取前3道题
        questions_data.append({
            "exercise_id": exercise["id"],
            "poetry_id": poetry_id,
            "source_exercise_id": exercise["id"],
            "order": idx
        })
    
    quiz_data = {
        "quiz_type": "single",
        "poetry_ids": [poetry_id],
        "title": "测试测验",
        "description": "这是一个测试测验",
        "time_limit": 0,
        "total_score": 100,
        "pass_score": 60,
        "class_id": None,
        "start_time": None,
        "end_time": None,
        "questions": questions_data
    }
    
    print("测验数据:")
    print(json.dumps(quiz_data, indent=2, ensure_ascii=False, default=str))
    
    # 5. 创建测验
    print("\n5. 创建测验...")
    create_response = requests.post(
        f"{BASE_URL}/quizzes",
        json=quiz_data,
        headers=headers
    )
    
    print(f"响应状态码: {create_response.status_code}")
    print(f"响应内容:")
    
    try:
        response_json = create_response.json()
        print(json.dumps(response_json, indent=2, ensure_ascii=False, default=str))
        
        if create_response.status_code == 201:
            print("\n✓ 测验创建成功！")
        else:
            print(f"\n✗ 测验创建失败: {create_response.status_code}")
            
            # 显示详细的验证错误
            if "detail" in response_json and isinstance(response_json["detail"], list):
                print("\n验证错误详情:")
                for error in response_json["detail"]:
                    print(f"  - 字段: {'.'.join(map(str, error.get('loc', [])))}")
                    print(f"    错误: {error.get('msg', '')}")
                    print(f"    类型: {error.get('type', '')}")
                    if 'ctx' in error:
                        print(f"    上下文: {error['ctx']}")
    except Exception as e:
        print(f"解析响应失败: {e}")
        print(f"原始响应: {create_response.text}")


if __name__ == "__main__":
    test_quiz_create()
