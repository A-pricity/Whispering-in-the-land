#!/usr/bin/env python3
"""
测试班级API的脚本
"""
import requests
import json

BASE_URL = "http://localhost:8000/api/v1"

def test_login_and_get_classes():
    """测试登录并获取班级信息"""
    
    # 首先尝试登录教师账号
    login_data = {
        "username": "teacher1",
        "password": "password123"
    }
    
    print("1. 尝试教师登录...")
    response = requests.post(f"{BASE_URL}/auth/login", data=login_data, headers={"Content-Type": "application/x-www-form-urlencoded"})
    
    if response.status_code == 200:
        token_data = response.json()
        token = token_data.get("access_token")
        headers = {"Authorization": f"Bearer {token}"}
        
        print("✓ 教师登录成功")
        
        # 获取教师的班级列表
        print("2. 获取教师班级列表...")
        classes_response = requests.get(f"{BASE_URL}/classes", headers=headers)
        
        if classes_response.status_code == 200:
            classes = classes_response.json()
            print(f"✓ 获取到 {len(classes)} 个班级")
            
            if classes:
                class_id = classes[0]["id"]
                print(f"3. 测试班级详情 (ID: {class_id})...")
                
                # 获取班级详情
                detail_response = requests.get(f"{BASE_URL}/classes/{class_id}", headers=headers)
                if detail_response.status_code == 200:
                    class_detail = detail_response.json()
                    print(f"✓ 班级详情: {class_detail['name']}")
                else:
                    print(f"✗ 获取班级详情失败: {detail_response.status_code}")
                
                # 获取班级学生列表
                print("4. 测试班级学生列表...")
                students_response = requests.get(f"{BASE_URL}/classes/{class_id}/students", headers=headers)
                if students_response.status_code == 200:
                    students = students_response.json()
                    print(f"✓ 获取到 {len(students)} 个学生")
                    for student in students:
                        print(f"  - {student['username']} ({student['email']})")
                else:
                    print(f"✗ 获取学生列表失败: {students_response.status_code}")
                    print(f"错误信息: {students_response.text}")
        else:
            print(f"✗ 获取班级列表失败: {classes_response.status_code}")
    else:
        print(f"✗ 教师登录失败: {response.status_code}")
        print(f"错误信息: {response.text}")

if __name__ == "__main__":
    test_login_and_get_classes()