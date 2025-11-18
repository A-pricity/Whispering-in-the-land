"""
测试测验结果API
"""
import requests

# 测试的quiz_record_id
quiz_record_id = "0c30f517-d00f-461e-bbaa-34af228b09d0"

# 需要先登录获取token
print("请提供登录信息以测试API:")
username = input("用户名: ")
password = input("密码: ")

# 登录
login_response = requests.post(
    "http://localhost:8000/api/v1/auth/login",
    data={"username": username, "password": password}
)

if login_response.status_code != 200:
    print(f"登录失败: {login_response.text}")
    exit(1)

token = login_response.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# 测试测验结果API
print(f"\n测试 GET /api/v1/quizzes/results/{quiz_record_id}")
response = requests.get(
    f"http://localhost:8000/api/v1/quizzes/results/{quiz_record_id}",
    headers=headers
)

print(f"状态码: {response.status_code}")
print(f"响应头: {response.headers}")
print(f"响应内容: {response.text[:500]}")

if response.status_code == 500:
    print("\n❌ 返回500错误")
    print("请检查后端日志")
elif response.status_code == 200:
    print("\n✅ API正常工作")
else:
    print(f"\n⚠️  返回状态码: {response.status_code}")
